// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT license. See LICENSE file in the project root for details.

import assert = require("assert");
import * as fs from "fs";
import * as os from "os";
import * as path from "path";
import Sinon = require("sinon");
import proxyquire = require("proxyquire");

suite("setNewArchCommand", function () {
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

    function createMockProject(projectPath: string) {
        return {
            getOrUpdateNodeModulesRoot: () => projectPath,
            getPackager: () => ({
                getProjectPath: () => projectPath,
            }),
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
        const showWarningMessageStub = Sinon.stub();

        class FakeFileSystem {
            public writeFile = writeFileStub;
        }

        class FakeCommandExecutor {
            public spawn = spawnStub;
        }

        class FakeCommand {
            public static formInstance(this: new () => any): any {
                return new this();
            }
        }

        const module = proxyquire.noCallThru()("../../../src/extension/commands/setNewArch", {
            vscode: {
                window: {
                    showQuickPick: showQuickPickStub,
                    showWarningMessage: showWarningMessageStub,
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
        }) as typeof import("../../../src/extension/commands/setNewArch");

        return {
            SetNewArch: module.SetNewArch,
            logger,
            showWarningMessageStub,
        };
    }

    async function runCommand(
        commandClass: typeof import("../../../src/extension/commands/setNewArch").SetNewArch,
    ): Promise<void> {
        const command = commandClass.formInstance();
        (command as any).project = createMockProject(tempDir);
        await command.baseFn();
    }

    function setInstalledReactNativeVersion(version: string, projectPath = tempDir): void {
        const reactNativePath = path.join(projectPath, "node_modules", "react-native");
        fs.mkdirSync(reactNativePath, { recursive: true });
        fs.writeFileSync(path.join(reactNativePath, "package.json"), JSON.stringify({ version }));
    }

    setup(function () {
        tempDir = fs.mkdtempSync(path.join(os.tmpdir(), "setNewArch-test-"));
        setInstalledReactNativeVersion("0.81.0");
    });

    teardown(function () {
        removeDirRecursive(tempDir);
    });

    for (const { platform, configPath, content } of [
        {
            platform: "Android",
            configPath: path.join("android", "gradle.properties"),
            content: "newArchEnabled=true",
        },
        {
            platform: "iOS",
            configPath: path.join("ios", "Podfile"),
            content: "use_react_native!(:path => config[:reactNativePath])",
        },
    ]) {
        for (const version of ["0.82.0", "0.83.0"]) {
            test(`should warn without changing ${platform} configuration on React Native ${version}`, async function () {
                setInstalledReactNativeVersion(version);
                const filePath = path.join(tempDir, configPath);
                fs.mkdirSync(path.dirname(filePath), { recursive: true });
                fs.writeFileSync(filePath, content);
                const showQuickPickStub = Sinon.stub();
                showQuickPickStub.onFirstCall().returns(Promise.resolve(platform));
                showQuickPickStub.onSecondCall().returns(Promise.resolve("false"));
                const writeFileStub = Sinon.stub();
                const spawnStub = Sinon.stub();
                const { SetNewArch, showWarningMessageStub } = createCommandModule(
                    showQuickPickStub,
                    writeFileStub,
                    spawnStub,
                );

                await runCommand(SetNewArch);

                Sinon.assert.calledOnce(showWarningMessageStub);
                Sinon.assert.calledWithExactly(
                    showWarningMessageStub,
                    "The New Architecture cannot be disabled in React Native 0.82 or later.",
                    { modal: true },
                );
                Sinon.assert.notCalled(writeFileStub);
                Sinon.assert.notCalled(spawnStub);
            });
        }
    }

    test("should warn and leave configuration unchanged when the installed version is invalid", async function () {
        setInstalledReactNativeVersion("invalid");
        const androidPath = path.join(tempDir, "android");
        fs.mkdirSync(androidPath);
        fs.writeFileSync(path.join(androidPath, "gradle.properties"), "newArchEnabled=true");
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("Android"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("false"));
        const writeFileStub = Sinon.stub();
        const spawnStub = Sinon.stub();
        const { SetNewArch, showWarningMessageStub } = createCommandModule(
            showQuickPickStub,
            writeFileStub,
            spawnStub,
        );

        await runCommand(SetNewArch);

        Sinon.assert.calledWithExactly(
            showWarningMessageStub,
            "Cannot disable the New Architecture because the installed React Native version could not be determined.",
        );
        Sinon.assert.notCalled(writeFileStub);
        Sinon.assert.notCalled(spawnStub);
    });

    test("should update only the project whose version permits disabling when commands overlap", async function () {
        const legacyProjectPath = tempDir;
        const newerProjectPath = path.join(tempDir, "newer-project");
        setInstalledReactNativeVersion("0.82.0", newerProjectPath);
        for (const projectPath of [legacyProjectPath, newerProjectPath]) {
            const androidPath = path.join(projectPath, "android");
            fs.mkdirSync(androidPath);
            fs.writeFileSync(path.join(androidPath, "gradle.properties"), "newArchEnabled=true");
        }

        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onCall(0).returns(Promise.resolve("Android"));
        showQuickPickStub.onCall(1).returns(Promise.resolve("false"));
        showQuickPickStub.onCall(2).returns(Promise.resolve("Android"));
        showQuickPickStub.onCall(3).returns(Promise.resolve("false"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const { SetNewArch, showWarningMessageStub } = createCommandModule(
            showQuickPickStub,
            writeFileStub,
            Sinon.stub(),
        );
        const command = SetNewArch.formInstance();

        const legacyProject = createMockProject(legacyProjectPath);
        const versionCheckStarted = new Promise<void>(resolve => {
            Object.assign(command, {
                project: {
                    ...legacyProject,
                    getOrUpdateNodeModulesRoot: () => {
                        resolve();
                        return legacyProject.getOrUpdateNodeModulesRoot();
                    },
                },
            });
        });

        const firstRun = command.baseFn();
        await Promise.race([versionCheckStarted, firstRun]);
        Object.assign(command, { project: createMockProject(newerProjectPath) });
        await Promise.all([firstRun, command.baseFn()]);

        Sinon.assert.calledOnce(writeFileStub);
        Sinon.assert.calledWithExactly(
            writeFileStub,
            path.join(legacyProjectPath, "android", "gradle.properties"),
            "newArchEnabled=false",
        );
        Sinon.assert.calledOnce(showWarningMessageStub);
    });

    test("should update existing Android newArchEnabled property", async function () {
        const androidPath = path.join(tempDir, "android");
        const gradleFilePath = path.join(androidPath, "gradle.properties");
        fs.mkdirSync(androidPath, { recursive: true });
        fs.writeFileSync(gradleFilePath, "android.useAndroidX=true\nnewArchEnabled=false");
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("Android"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("true"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { SetNewArch } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(SetNewArch);

        assert.strictEqual(writeFileStub.calledOnce, true);
        assert.strictEqual(writeFileStub.firstCall.args[0], gradleFilePath);
        assert.strictEqual(
            writeFileStub.firstCall.args[1],
            "android.useAndroidX=true\nnewArchEnabled=true",
        );
        assert.strictEqual(spawnStub.called, false);
    });

    test("should append missing Android newArchEnabled property", async function () {
        const androidPath = path.join(tempDir, "android");
        const gradleFilePath = path.join(androidPath, "gradle.properties");
        fs.mkdirSync(androidPath, { recursive: true });
        fs.writeFileSync(gradleFilePath, "android.useAndroidX=true");
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("Android"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("false"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { SetNewArch } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(SetNewArch);

        assert.strictEqual(writeFileStub.calledOnce, true);
        assert.strictEqual(writeFileStub.firstCall.args[0], gradleFilePath);
        assert.strictEqual(
            writeFileStub.firstCall.args[1],
            "android.useAndroidX=true\nnewArchEnabled=false",
        );
        assert.strictEqual(spawnStub.called, false);
    });

    for (const eol of ["\n", "\r\n"]) {
        for (const enabled of ["true", "false"]) {
            const previous = enabled === "true" ? "false" : "true";
            const comments = `# newArchEnabled=${previous}${eol} \t! newArchEnabled=${previous}`;
            const cases = [
                {
                    name: "preserve hash and exclamation comments before an active key",
                    input: `${comments}${eol}newArchEnabled=${previous}${eol}`,
                    expected: `${comments}${eol}newArchEnabled=${enabled}${eol}`,
                },
                {
                    name: "append an active key after comments without a final newline",
                    input: comments,
                    expected: `${comments}${eol}newArchEnabled=${enabled}`,
                },
                {
                    name: "append an active key after comments with a final newline",
                    input: `${comments}${eol}`,
                    expected: `${comments}${eol}newArchEnabled=${enabled}`,
                },
                {
                    name: "preserve indentation, spacing and trailing whitespace",
                    input: `android.useAndroidX=true${eol}\tnewArchEnabled \t= \t${previous} \t${eol}`,
                    expected: `android.useAndroidX=true${eol}\tnewArchEnabled \t= \t${enabled} \t${eol}`,
                },
                {
                    name: "update the last effective duplicate key and preserve later comments",
                    input: `newArchEnabled=${enabled}${eol}${comments}${eol}newArchEnabled=${previous}  ${eol}# newArchEnabled=${previous}${eol}`,
                    expected: `newArchEnabled=${enabled}${eol}${comments}${eol}newArchEnabled=${enabled}  ${eol}# newArchEnabled=${previous}${eol}`,
                },
                {
                    name: "leave earlier duplicate keys unchanged",
                    input: `newArchEnabled=${previous}${eol}newArchEnabled=${previous}`,
                    expected: `newArchEnabled=${previous}${eol}newArchEnabled=${enabled}`,
                },
                {
                    name: "not match a property name inside another key or value",
                    input: `other.newArchEnabled=${previous}${eol}example=newArchEnabled=${previous}${eol}`,
                    expected: `other.newArchEnabled=${previous}${eol}example=newArchEnabled=${previous}${eol}newArchEnabled=${enabled}`,
                },
                {
                    name: "append after unrelated properties",
                    input: `android.useAndroidX=true${eol}`,
                    expected: `android.useAndroidX=true${eol}newArchEnabled=${enabled}`,
                },
            ];

            for (const { name, input, expected } of cases) {
                test(`should ${name} (${enabled}, ${JSON.stringify(eol)})`, async function () {
                    const androidPath = path.join(tempDir, "android");
                    const gradleFilePath = path.join(androidPath, "gradle.properties");
                    fs.mkdirSync(androidPath, { recursive: true });
                    fs.writeFileSync(gradleFilePath, input);
                    const showQuickPickStub = Sinon.stub();
                    showQuickPickStub.onFirstCall().returns(Promise.resolve("Android"));
                    showQuickPickStub.onSecondCall().returns(Promise.resolve(enabled));
                    const writeFileStub = Sinon.stub().returns(Promise.resolve());
                    const spawnStub = Sinon.stub().returns(Promise.resolve());
                    const { SetNewArch } = createCommandModule(
                        showQuickPickStub,
                        writeFileStub,
                        spawnStub,
                    );

                    await runCommand(SetNewArch);

                    assert.strictEqual(writeFileStub.calledOnce, true);
                    assert.strictEqual(writeFileStub.firstCall.args[0], gradleFilePath);
                    assert.strictEqual(writeFileStub.firstCall.args[1], expected);
                    assert.strictEqual(spawnStub.called, false);
                });
            }
        }
    }

    test("should add an active Android key to an empty file", async function () {
        const androidPath = path.join(tempDir, "android");
        const gradleFilePath = path.join(androidPath, "gradle.properties");
        fs.mkdirSync(androidPath, { recursive: true });
        fs.writeFileSync(gradleFilePath, "");
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("Android"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("true"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { SetNewArch } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(SetNewArch);

        assert.strictEqual(writeFileStub.calledOnce, true);
        assert.strictEqual(writeFileStub.firstCall.args[1], "newArchEnabled=true");
        assert.strictEqual(spawnStub.called, false);
    });

    test("should remove iOS new architecture disable line and install pods when enabling", async function () {
        setInstalledReactNativeVersion("0.82.0");
        const iosPath = path.join(tempDir, "ios");
        const podfilePath = path.join(iosPath, "Podfile");
        fs.mkdirSync(iosPath, { recursive: true });
        fs.writeFileSync(
            podfilePath,
            "ENV['RCT_NEW_ARCH_ENABLED'] = '0'\nuse_react_native!(:path => config[:reactNativePath])",
        );
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("iOS"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("true"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { SetNewArch } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(SetNewArch);

        assert.strictEqual(writeFileStub.calledOnce, true);
        assert.strictEqual(writeFileStub.firstCall.args[0], podfilePath);
        assert.strictEqual(
            writeFileStub.firstCall.args[1],
            "use_react_native!(:path => config[:reactNativePath])",
        );
        assert.strictEqual(spawnStub.calledWithExactly("pod", ["install"]), true);
    });

    test("should prepend iOS new architecture disable line and install pods when disabling", async function () {
        const iosPath = path.join(tempDir, "ios");
        const podfilePath = path.join(iosPath, "Podfile");
        fs.mkdirSync(iosPath, { recursive: true });
        fs.writeFileSync(podfilePath, "use_react_native!(:path => config[:reactNativePath])");
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("iOS"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("false"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { SetNewArch } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(SetNewArch);

        assert.strictEqual(writeFileStub.calledOnce, true);
        assert.strictEqual(writeFileStub.firstCall.args[0], podfilePath);
        assert.strictEqual(
            writeFileStub.firstCall.args[1],
            "ENV['RCT_NEW_ARCH_ENABLED'] = '0'\nuse_react_native!(:path => config[:reactNativePath])",
        );
        assert.strictEqual(spawnStub.calledWithExactly("pod", ["install"]), true);
    });

    test("should not write or install pods when enabling iOS new architecture and disable line is already absent", async function () {
        const iosPath = path.join(tempDir, "ios");
        const podfilePath = path.join(iosPath, "Podfile");
        fs.mkdirSync(iosPath, { recursive: true });
        fs.writeFileSync(podfilePath, "use_react_native!(:path => config[:reactNativePath])");
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("iOS"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("true"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { SetNewArch } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(SetNewArch);

        assert.strictEqual(writeFileStub.called, false);
        assert.strictEqual(spawnStub.called, false);
    });

    test("should not write or install pods when disabling iOS new architecture and disable line already exists", async function () {
        const iosPath = path.join(tempDir, "ios");
        const podfilePath = path.join(iosPath, "Podfile");
        fs.mkdirSync(iosPath, { recursive: true });
        fs.writeFileSync(
            podfilePath,
            "ENV['RCT_NEW_ARCH_ENABLED'] = '0'\nuse_react_native!(:path => config[:reactNativePath])",
        );
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("iOS"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("false"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { SetNewArch } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(SetNewArch);

        assert.strictEqual(writeFileStub.called, false);
        assert.strictEqual(spawnStub.called, false);
    });

    test("should return without writing when the platform selection is cancelled", async function () {
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve(undefined));
        showQuickPickStub.onSecondCall().returns(Promise.resolve("true"));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { SetNewArch } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(SetNewArch);

        assert.strictEqual(showQuickPickStub.calledOnce, true);
        assert.strictEqual(writeFileStub.called, false);
        assert.strictEqual(spawnStub.called, false);
    });

    test("should return without writing when new architecture selection is cancelled", async function () {
        const showQuickPickStub = Sinon.stub();
        showQuickPickStub.onFirstCall().returns(Promise.resolve("Android"));
        showQuickPickStub.onSecondCall().returns(Promise.resolve(undefined));
        const writeFileStub = Sinon.stub().returns(Promise.resolve());
        const spawnStub = Sinon.stub().returns(Promise.resolve());
        const { SetNewArch } = createCommandModule(showQuickPickStub, writeFileStub, spawnStub);

        await runCommand(SetNewArch);

        assert.strictEqual(writeFileStub.called, false);
        assert.strictEqual(spawnStub.called, false);
    });
});
