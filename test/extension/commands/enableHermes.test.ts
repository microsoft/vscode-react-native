// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT license. See LICENSE file in the project root for details.

import assert = require("assert");
import * as fs from "fs";
import * as os from "os";
import * as path from "path";
import Sinon = require("sinon");
import proxyquire = require("proxyquire");

suite("enableHermesCommand", function () {
    let tempDir: string;

    function removeDirRecursive(dirPath: string): void {
        if (fs.existsSync(dirPath)) {
            fs.readdirSync(dirPath).forEach(file => {
                const currentPath = path.join(dirPath, file);
                if (fs.lstatSync(currentPath).isDirectory()) {
                    removeDirRecursive(currentPath);
                } else {
                    fs.unlinkSync(currentPath);
                }
            });
            fs.rmdirSync(dirPath);
        }
    }

    function createMockProject(projectPath: string): any {
        return {
            getPackager: () => ({
                getProjectPath: () => projectPath,
            }),
            getOrUpdateNodeModulesRoot: () => projectPath,
        };
    }

    function createCommandModule(
        showQuickPickStub: Sinon.SinonStub,
        writeFileStub: Sinon.SinonStub,
        spawnStub: Sinon.SinonStub,
        logger = {
            info: Sinon.stub(),
            error: Sinon.stub(),
            warning: Sinon.stub(),
            debug: Sinon.stub(),
        },
    ) {
        const getVersionsStub = Sinon.stub().returns(
            Promise.resolve({ reactNativeVersion: "0.80.0" }),
        );
        const showWarningMessageStub = Sinon.stub().returns(Promise.resolve(undefined));
        const openExternalStub = Sinon.stub().returns(Promise.resolve(true));

        class FakeFileSystem {
            public writeFile = writeFileStub;
        }

        class FakeCommandExecutor {
            public spawn = spawnStub;
        }

        class FakeCommand {
            public static formInstance() {
                return new this();
            }
        }

        const module = proxyquire.noCallThru()("../../../src/extension/commands/enableHermes", {
            vscode: {
                window: {
                    showQuickPick: showQuickPickStub,
                    showWarningMessage: showWarningMessageStub,
                },
                Uri: { parse: (uri: string) => uri },
                env: { openExternal: openExternalStub },
            },
            "../../common/projectVersionHelper": {
                ProjectVersionHelper: {
                    getReactNativePackageVersionsFromNodeModules: getVersionsStub,
                    isCanaryVersion: (version: string) => version.startsWith("0.0."),
                },
            },
            "../../common/node/fileSystem": {
                FileSystem: FakeFileSystem,
            },
            "../../common/commandExecutor": {
                CommandExecutor: FakeCommandExecutor,
            },
            "../appLauncher": {
                AppLauncher: {
                    getNodeModulesRootByProjectPath: () => path.join(tempDir, "node_modules"),
                },
            },
            "../log/OutputChannelLogger": {
                OutputChannelLogger: {
                    getMainChannel: () => logger,
                },
            },
            "./util/command": {
                Command: FakeCommand,
            },
        }) as typeof import("../../../src/extension/commands/enableHermes");

        return {
            EnableHermes: module.EnableHermes,
            logger,
            getVersionsStub,
            showWarningMessageStub,
            openExternalStub,
        };
    }

    async function runCommand(
        commandClass: typeof import("../../../src/extension/commands/enableHermes").EnableHermes,
    ): Promise<void> {
        const command = commandClass.formInstance();
        (command as any).project = createMockProject(tempDir);
        await command.baseFn();
    }

    setup(function () {
        tempDir = fs.mkdtempSync(path.join(os.tmpdir(), "enableHermes-test-"));
    });

    teardown(function () {
        removeDirRecursive(tempDir);
    });

    test("should stop immediately when the platform selection is cancelled", async function () {
        const showQuickPickStub = Sinon.stub().returns(Promise.resolve(undefined));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { EnableHermes } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(EnableHermes);

        assert.strictEqual(showQuickPickStub.calledOnce, true);
        assert.strictEqual(writeFileStub.called, false);
        assert.strictEqual(spawnStub.called, false);
    });

    for (const platform of ["Android", "iOS"]) {
        test(`should not change ${platform} when the Hermes selection is cancelled`, async function () {
            const showQuickPickStub = Sinon.stub();
            showQuickPickStub.onFirstCall().returns(Promise.resolve(platform));
            showQuickPickStub.onSecondCall().returns(Promise.resolve(undefined));
            const writeFileStub = Sinon.stub().returns(Promise.resolve());
            const spawnStub = Sinon.stub().returns(Promise.resolve());
            const { EnableHermes } = createCommandModule(
                showQuickPickStub,
                writeFileStub,
                spawnStub,
            );

            await runCommand(EnableHermes);

            assert.strictEqual(showQuickPickStub.calledTwice, true);
            assert.strictEqual(writeFileStub.called, false);
            assert.strictEqual(spawnStub.called, false);
        });
    }

    test("should warn when iOS Podfile is missing", async function () {
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("iOS"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("true"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { EnableHermes, logger } = createCommandModule(
            showQuickPickStub,
            writeFileStub,
            spawnStub,
        );

        await runCommand(EnableHermes);

        assert.strictEqual(logger.warning.calledWithExactly("Podfile not found"), true);
        assert.strictEqual(writeFileStub.called, false);
        assert.strictEqual(spawnStub.called, false);
    });

    test("should update Android hermesEnabled property", async function () {
        const androidPath = path.join(tempDir, "android");
        const gradleFilePath = path.join(androidPath, "gradle.properties");
        fs.mkdirSync(androidPath, { recursive: true });
        fs.writeFileSync(gradleFilePath, "android.useAndroidX=true\nhermesEnabled=false");
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("Android"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("true"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { EnableHermes, getVersionsStub } = createCommandModule(
            showQuickPickStub,
            writeFileStub,
            spawnStub,
        );

        await runCommand(EnableHermes);

        assert.strictEqual(writeFileStub.calledOnce, true);
        assert.strictEqual(writeFileStub.firstCall.args[0], gradleFilePath);
        assert.strictEqual(
            writeFileStub.firstCall.args[1],
            "android.useAndroidX=true\nhermesEnabled=true",
        );
        assert.strictEqual(getVersionsStub.called, false);
        assert.strictEqual(spawnStub.called, false);
    });

    test("should preserve a commented Android property and add an active one", async function () {
        const androidPath = path.join(tempDir, "android");
        const gradleFilePath = path.join(androidPath, "gradle.properties");
        fs.mkdirSync(androidPath, { recursive: true });
        fs.writeFileSync(gradleFilePath, "android.useAndroidX=true\n# hermesEnabled=false");
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("Android"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("true"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { EnableHermes } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(EnableHermes);

        assert.strictEqual(writeFileStub.calledOnce, true);
        assert.strictEqual(
            writeFileStub.firstCall.args[1],
            "android.useAndroidX=true\n# hermesEnabled=false \nhermesEnabled=true",
        );
        assert.strictEqual(spawnStub.called, false);
    });

    for (const platform of ["Android", "iOS"]) {
        for (const version of ["0.81.0", "0.82.0", "0.0.0"]) {
            test(`should block disabling Hermes on ${platform} for React Native ${version}`, async function () {
                const showQuickPickStub = Sinon.stub();
                showQuickPickStub.onFirstCall().returns(Promise.resolve(platform));
                showQuickPickStub.onSecondCall().returns(Promise.resolve("false"));
                const writeFileStub = Sinon.stub().returns(Promise.resolve());
                const spawnStub = Sinon.stub().returns(Promise.resolve());
                const stubs = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);
                stubs.getVersionsStub.returns(Promise.resolve({ reactNativeVersion: version }));

                await runCommand(stubs.EnableHermes);

                assert.strictEqual(stubs.getVersionsStub.calledWithExactly(tempDir), true);
                assert.strictEqual(stubs.showWarningMessageStub.calledOnce, true);
                assert.strictEqual(writeFileStub.called, false);
                assert.strictEqual(spawnStub.called, false);
                assert.strictEqual(stubs.openExternalStub.called, false);
            });
        }
    }

    test("should open JSC instructions when requested", async function () {
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("Android"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("false"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const stubs = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);
        stubs.getVersionsStub.returns(Promise.resolve({ reactNativeVersion: "0.81.0" }));
        stubs.showWarningMessageStub.returns(Promise.resolve("Open JSC setup instructions"));

        await runCommand(stubs.EnableHermes);

        assert.strictEqual(
            stubs.openExternalStub.calledWithExactly(
                "https://github.com/react-native-community/javascriptcore#installation",
            ),
            true,
        );
        assert.strictEqual(writeFileStub.called, false);
        assert.strictEqual(spawnStub.called, false);
    });

    test("should not disable Hermes when the React Native version is invalid", async function () {
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("Android"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("false"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const stubs = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);
        stubs.getVersionsStub.returns(Promise.resolve({ reactNativeVersion: "SemverInvalid" }));

        await assert.rejects(() => runCommand(stubs.EnableHermes), /unable to determine/);

        assert.strictEqual(writeFileStub.called, false);
        assert.strictEqual(spawnStub.called, false);
    });

    test("should not disable Hermes when reading the React Native version fails", async function () {
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("Android"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("false"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const stubs = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);
        const error = new Error("React Native version unavailable");
        stubs.getVersionsStub.returns(Promise.reject(error));

        await assert.rejects(
            () => runCommand(stubs.EnableHermes),
            (actual: unknown) => actual === error,
        );

        assert.strictEqual(writeFileStub.called, false);
        assert.strictEqual(spawnStub.called, false);
    });

    test("should disable Hermes on Android for React Native 0.80", async function () {
        const androidPath = path.join(tempDir, "android");
        const gradleFilePath = path.join(androidPath, "gradle.properties");
        fs.mkdirSync(androidPath, { recursive: true });
        fs.writeFileSync(gradleFilePath, "hermesEnabled=true");
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("Android"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("false"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const stubs = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(stubs.EnableHermes);

        assert.strictEqual(
            writeFileStub.calledWithExactly(gradleFilePath, "hermesEnabled=false"),
            true,
        );
        assert.strictEqual(stubs.showWarningMessageStub.called, false);
        assert.strictEqual(spawnStub.called, false);
    });

    test("should disable Hermes on iOS for React Native 0.80", async function () {
        const iosPath = path.join(tempDir, "ios");
        const podfilePath = path.join(iosPath, "Podfile");
        fs.mkdirSync(iosPath, { recursive: true });
        fs.writeFileSync(podfilePath, "use_react_native!(\n    :hermes_enabled => true\n)");
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("iOS"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("false"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const stubs = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(stubs.EnableHermes);

        assert.strictEqual(
            writeFileStub.calledWithExactly(
                podfilePath,
                "use_react_native!(\n    :hermes_enabled => false\n)",
            ),
            true,
        );
        assert.strictEqual(spawnStub.calledWithExactly("pod", ["install"]), true);
        assert.strictEqual(stubs.showWarningMessageStub.called, false);
    });

    for (const value of ["true", "false"]) {
        test(`should skip writing and installing pods when iOS Hermes is already ${value}`, async function () {
            const iosPath = path.join(tempDir, "ios");
            fs.mkdirSync(iosPath, { recursive: true });
            fs.writeFileSync(
                path.join(iosPath, "Podfile"),
                `use_react_native!(\n    :hermes_enabled  =>  ${value}\n)`,
            );
            const showQuickPickStub = Sinon.stub();
            showQuickPickStub.onFirstCall().returns(Promise.resolve("iOS"));
            showQuickPickStub.onSecondCall().returns(Promise.resolve(value));
            const writeFileStub = Sinon.stub().returns(Promise.resolve());
            const spawnStub = Sinon.stub().returns(Promise.resolve());
            const { EnableHermes } = createCommandModule(
                showQuickPickStub,
                writeFileStub,
                spawnStub,
            );

            await runCommand(EnableHermes);

            assert.strictEqual(writeFileStub.called, false);
            assert.strictEqual(spawnStub.called, false);
        });
    }

    async function selectOnIOS(podfile: string, ...selections: string[]) {
        const podfilePath = path.join(tempDir, "ios", "Podfile");
        fs.mkdirSync(path.dirname(podfilePath), { recursive: true });
        fs.writeFileSync(podfilePath, podfile);
        const showQuickPickStub = Sinon.stub();
        selections.forEach((selection, index) => {
            showQuickPickStub.onCall(index * 2).returns(Promise.resolve("iOS"));
            showQuickPickStub.onCall(index * 2 + 1).returns(Promise.resolve(selection));
        });
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { EnableHermes } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        for (let i = 0; i < selections.length; i++) {
            await runCommand(EnableHermes);
            if (writeFileStub.called) {
                fs.writeFileSync(podfilePath, writeFileStub.lastCall.args[1]);
            }
        }

        return { podfile: fs.readFileSync(podfilePath, "utf-8"), installs: spawnStub.callCount };
    }

    const getPodfile = (value: string) =>
        `use_react_native!(\n    :path => config[:reactNativePath],\n    :hermes_enabled => ${value}\n)\n`;
    const expoValue =
        "podfile_properties['expo.jsEngine'] == nil || podfile_properties['expo.jsEngine'] == 'hermes'";

    for (const value of [expoValue, "flags[:hermes_enabled]"]) {
        for (const selection of ["true", "false"]) {
            for (const rest of [",", "", ", # engine", ",\r", " ,", "\t,", ",\t# engine"]) {
                test(`should replace the whole iOS template value ${JSON.stringify(
                    value + rest,
                )} with ${selection}`, async function () {
                    assert.deepStrictEqual(await selectOnIOS(getPodfile(value + rest), selection), {
                        podfile: getPodfile(selection + rest),
                        installs: 1,
                    });
                });
            }
        }
    }

    test("should change an iOS template value once when the same selection is made twice", async function () {
        assert.deepStrictEqual(await selectOnIOS(getPodfile(`${expoValue},`), "true", "true"), {
            podfile: getPodfile("true,"),
            installs: 1,
        });
    });

    for (const [value, expected] of [
        ["true,", "false,"],
        ["ENV['X'] == '1',", "false['X'] == '1',"],
        [
            "flags[:hermes_enabled] ||\n        ENV['X'],",
            "false[:hermes_enabled] ||\n        ENV['X'],",
        ],
    ]) {
        test(`should replace only the first word of the iOS value ${JSON.stringify(
            value,
        )}`, async function () {
            assert.deepStrictEqual(await selectOnIOS(getPodfile(value), "false"), {
                podfile: getPodfile(expected),
                installs: 1,
            });
        });
    }

    test("should update iOS hermes flag and install pods", async function () {
        const iosPath = path.join(tempDir, "ios");
        const podfilePath = path.join(iosPath, "Podfile");
        fs.mkdirSync(iosPath, { recursive: true });
        fs.writeFileSync(
            podfilePath,
            "use_react_native!(\n    :path => config[:reactNativePath],\n    :hermes_enabled => false\n)",
        );
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("iOS"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("true"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { EnableHermes } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(EnableHermes);

        assert.strictEqual(writeFileStub.calledOnce, true);
        assert.strictEqual(writeFileStub.firstCall.args[0], podfilePath);
        assert.strictEqual(
            writeFileStub.firstCall.args[1].includes(":hermes_enabled => true"),
            true,
        );
        assert.strictEqual(spawnStub.calledWithExactly("pod", ["install"]), true);
    });
});
