// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT license. See LICENSE file in the project root for details.

import assert = require("assert");
import * as fs from "fs";
import * as os from "os";
import * as path from "path";
import Sinon = require("sinon");
import proxyquire = require("proxyquire");
import { PlatformType } from "../../../src/extension/launchArgs";
import { ExponentHelper } from "../../../src/extension/exponent/exponentHelper";
import { ExponentPlatform } from "../../../src/extension/exponent/exponentPlatform";
import { Packager } from "../../../src/common/packager";
import { rimrafAsync } from "../../common/utils";

suite("launchExpoWebCommand", function () {
    function createCommandModule(isExpo: boolean, expoHelper?: ExponentHelper) {
        const appHasExpoInstalledStub = Sinon.stub().returns(Promise.resolve(isExpo));
        const packager = { name: "packager" };
        const getPackagerStub = Sinon.stub().returns(packager);
        const runOptions = { platform: PlatformType.ExpoWeb };
        const getRunOptionsStub = Sinon.stub().returns(runOptions);
        const platformConstructorStub = Sinon.stub();
        const beforeStartPackagerStub = Sinon.stub().returns(Promise.resolve());
        const startPackagerStub = Sinon.stub().returns(Promise.resolve());

        class FakeCommand {
            static formInstance(): any {
                return new this();
            }
        }

        class FakeExponentPlatform {
            public beforeStartPackager = beforeStartPackagerStub;
            public startPackager = startPackagerStub;

            constructor(receivedRunOptions: any, options: any) {
                platformConstructorStub(receivedRunOptions, options);
            }
        }

        const module = proxyquire.noCallThru()("../../../src/extension/commands/launchExpoWeb", {
            "vscode-nls": {
                loadMessageBundle: () => (_key: string, message: string) => message,
            },
            "../exponent/exponentPlatform": {
                ExponentPlatform: FakeExponentPlatform,
            },
            "../log/OutputChannelLogger": {
                OutputChannelLogger: {
                    getMainChannel: () => ({ info: Sinon.stub() }),
                },
            },
            "./util": {
                getRunOptions: getRunOptionsStub,
            },
            "./util/command": {
                Command: FakeCommand,
            },
        }) as typeof import("../../../src/extension/commands/launchExpoWeb");

        const project = {
            getExponentHelper: () => expoHelper || { appHasExpoInstalled: appHasExpoInstalledStub },
            getPackager: getPackagerStub,
        };

        return {
            launchExpoWeb: module.launchExpoWeb,
            project,
            packager,
            runOptions,
            appHasExpoInstalledStub,
            getPackagerStub,
            getRunOptionsStub,
            platformConstructorStub,
            beforeStartPackagerStub,
            startPackagerStub,
        };
    }

    test("should return without starting a platform for non-Expo projects", async function () {
        const {
            launchExpoWeb,
            project,
            appHasExpoInstalledStub,
            getPackagerStub,
            getRunOptionsStub,
            platformConstructorStub,
        } = createCommandModule(false);
        const command = launchExpoWeb.formInstance();
        (command as any).project = project;

        await command.baseFn();

        assert.strictEqual(appHasExpoInstalledStub.calledWithExactly(), true);
        assert.strictEqual(getRunOptionsStub.called, false);
        assert.strictEqual(getPackagerStub.called, false);
        assert.strictEqual(platformConstructorStub.called, false);
    });

    test("should prepare and start Expo Web with project run options", async function () {
        const {
            launchExpoWeb,
            project,
            packager,
            runOptions,
            appHasExpoInstalledStub,
            getPackagerStub,
            getRunOptionsStub,
            platformConstructorStub,
            beforeStartPackagerStub,
            startPackagerStub,
        } = createCommandModule(true);
        const command = launchExpoWeb.formInstance();
        (command as any).project = project;

        await command.baseFn();

        assert.strictEqual(appHasExpoInstalledStub.calledWithExactly(), true);
        assert.strictEqual(
            getRunOptionsStub.calledWithExactly(project, PlatformType.ExpoWeb),
            true,
        );
        assert.strictEqual(getPackagerStub.calledOnce, true);
        assert.deepStrictEqual(platformConstructorStub.firstCall.args, [runOptions, { packager }]);
        assert.strictEqual(beforeStartPackagerStub.calledOnce, true);
        assert.strictEqual(startPackagerStub.calledOnce, true);
        assert.strictEqual(beforeStartPackagerStub.calledBefore(startPackagerStub), true);
    });

    test("should wait for environment preparation before starting the packager", async function () {
        const { launchExpoWeb, project, beforeStartPackagerStub, startPackagerStub } =
            createCommandModule(true);
        const command = launchExpoWeb.formInstance();
        (command as any).project = project;
        let completePreparation: (() => void) | undefined;
        beforeStartPackagerStub.returns(
            new Promise<void>(resolve => {
                completePreparation = resolve;
            }),
        );

        const execution = command.baseFn();
        await Promise.resolve();

        assert.strictEqual(beforeStartPackagerStub.calledOnce, true);
        assert.strictEqual(startPackagerStub.called, false);
        assert(completePreparation);
        completePreparation();
        await execution;

        assert.strictEqual(startPackagerStub.calledOnce, true);
    });

    for (const stage of ["environment check", "environment preparation", "packager startup"]) {
        test(`should propagate a failure during ${stage}`, async function () {
            const {
                launchExpoWeb,
                project,
                appHasExpoInstalledStub,
                platformConstructorStub,
                beforeStartPackagerStub,
                startPackagerStub,
            } = createCommandModule(true);
            const command = launchExpoWeb.formInstance();
            (command as any).project = project;
            const failure = new Error(`Failed during ${stage}`);
            let failingStub = startPackagerStub;
            if (stage === "environment check") {
                failingStub = appHasExpoInstalledStub;
            } else if (stage === "environment preparation") {
                failingStub = beforeStartPackagerStub;
            }
            failingStub.returns(Promise.reject(failure));

            await assert.rejects(command.baseFn(), (error: unknown) => error === failure);

            assert.strictEqual(platformConstructorStub.called, stage !== "environment check");
            assert.strictEqual(beforeStartPackagerStub.called, stage !== "environment check");
            assert.strictEqual(startPackagerStub.called, stage === "packager startup");
        });
    }

    for (const nativeProject of ["android", "ios"]) {
        test(`should launch an Expo project containing a native ${nativeProject} project`, async function () {
            const projectRoot = fs.mkdtempSync(path.join(os.tmpdir(), "expo-web-"));
            try {
                fs.writeFileSync(
                    path.join(projectRoot, "package.json"),
                    JSON.stringify(
                        nativeProject === "android"
                            ? { dependencies: { expo: "~49.0.0" } }
                            : { devDependencies: { expo: "~49.0.0" } },
                    ),
                );
                fs.mkdirSync(path.join(projectRoot, nativeProject));
                if (nativeProject === "android") {
                    fs.writeFileSync(path.join(projectRoot, "android", "build.gradle"), "");
                } else {
                    fs.mkdirSync(path.join(projectRoot, "ios", "App.xcodeproj"));
                }

                const expoHelper = new ExponentHelper(projectRoot, projectRoot);
                assert.strictEqual(await expoHelper.isExpoManagedApp(), false);
                const { launchExpoWeb, project, startPackagerStub } = createCommandModule(
                    true,
                    expoHelper,
                );
                const command = launchExpoWeb.formInstance();
                (command as any).project = project;

                await command.baseFn();

                assert.strictEqual(startPackagerStub.calledOnce, true);
            } finally {
                await rimrafAsync(projectRoot, {});
            }
        });
    }

    test("should reject a native project without an Expo dependency", async function () {
        const projectRoot = fs.mkdtempSync(path.join(os.tmpdir(), "expo-web-"));
        try {
            fs.writeFileSync(path.join(projectRoot, "package.json"), JSON.stringify({}));
            fs.mkdirSync(path.join(projectRoot, "android"));
            fs.writeFileSync(path.join(projectRoot, "android", "build.gradle"), "");
            const expoHelper = new ExponentHelper(projectRoot, projectRoot);
            const { launchExpoWeb, project, startPackagerStub } = createCommandModule(
                false,
                expoHelper,
            );
            const command = launchExpoWeb.formInstance();
            (command as any).project = project;

            await command.baseFn();

            assert.strictEqual(startPackagerStub.called, false);
        } finally {
            await rimrafAsync(projectRoot, {});
        }
    });

    for (const platformType of [PlatformType.ExpoWeb, PlatformType.Exponent]) {
        test(`should prepare a native Expo project's entry point for ${platformType}`, async function () {
            const projectRoot = fs.mkdtempSync(path.join(os.tmpdir(), "expo-web-"));
            const lazyInitializeStub = Sinon.stub(
                Object.getPrototypeOf(new ExponentHelper(projectRoot, projectRoot)),
                "lazilyInitialize",
            ).returns(Promise.resolve());
            const packager = new Packager(projectRoot, projectRoot);
            try {
                fs.writeFileSync(
                    path.join(projectRoot, "package.json"),
                    JSON.stringify({
                        name: "test",
                        version: "1.0.0",
                        dependencies: { expo: "~49.0.0" },
                    }),
                );
                fs.writeFileSync(
                    path.join(projectRoot, "app.json"),
                    JSON.stringify({
                        expo: {
                            name: "test",
                            slug: "test",
                            sdkVersion: "49.0.0",
                            entryPoint: "index.js",
                        },
                    }),
                );
                fs.mkdirSync(path.join(projectRoot, "android"));
                fs.writeFileSync(path.join(projectRoot, "android", "build.gradle"), "");
                fs.mkdirSync(path.join(projectRoot, ".vscode"));
                fs.writeFileSync(path.join(projectRoot, "index.js"), "");
                const platform = new ExponentPlatform(
                    {
                        platform: platformType,
                        workspaceRoot: projectRoot,
                        projectRoot,
                        nodeModulesRoot: projectRoot,
                        reactNativeVersions: {
                            reactNativeVersion: "0.72.0",
                            reactNativeWindowsVersion: "",
                            reactNativeMacOSVersion: "",
                        },
                    },
                    { packager },
                );

                await platform.beforeStartPackager();

                const appJson = JSON.parse(
                    fs.readFileSync(path.join(projectRoot, "app.json"), "utf8"),
                );
                assert.strictEqual(
                    appJson.expo.entryPoint,
                    platformType === PlatformType.ExpoWeb
                        ? "index.js"
                        : path.join(".vscode", "exponentIndex.js"),
                );
                assert.strictEqual(
                    fs.existsSync(path.join(projectRoot, ".vscode", "exponentIndex.js")),
                    platformType === PlatformType.Exponent,
                );
            } finally {
                lazyInitializeStub.restore();
                packager.getStatusIndicator().dispose();
                await rimrafAsync(projectRoot, {});
            }
        });
    }
});
