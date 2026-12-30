// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT license. See LICENSE file in the project root for details.

import assert = require("assert");
import * as path from "path";
import proxyquire = require("proxyquire");
import Sinon = require("sinon");

suite("openFileAtLocation", function () {
    const projectRoot = path.resolve("test-project").toLowerCase();
    const sourceDir = path.join(projectRoot, "src");
    const nestedDir = path.join(sourceDir, "screens");
    const file = path.join(nestedDir, "App.tsx");

    async function runScript(...args: string[]) {
        const isReactNativeProject = Sinon.stub().returns(Promise.resolve(false));
        isReactNativeProject.withArgs(projectRoot).returns(Promise.resolve(true));
        const openFileAtLocation = Sinon.stub().returns(Promise.resolve());
        const getAppLauncherByProjectRootPath = Sinon.stub().returns({ openFileAtLocation });
        const originalArgv = process.argv;

        try {
            process.argv = [process.execPath, "openFileAtLocation.js", ...args];
            proxyquire.noCallThru()("../../src/extension/openFileAtLocation", {
                "../common/reactNativeProjectHelper": {
                    ReactNativeProjectHelper: { isReactNativeProject },
                },
                "./appLauncher": {
                    AppLauncher: { getAppLauncherByProjectRootPath },
                },
                "vscode-nls": {
                    MessageFormat: { bundle: "bundle" },
                    BundleFormat: { standalone: "standalone" },
                    config: () => () => undefined,
                    loadMessageBundle: () => (_key: string, message: string) => message,
                },
            });

            // The script runs on load and does not export its completion promise.
            await new Promise<void>(resolve => setImmediate(resolve));
        } finally {
            process.argv = originalArgv;
        }

        return { isReactNativeProject, getAppLauncherByProjectRootPath, openFileAtLocation };
    }

    test("searches parent directories and opens the file at the requested line", async function () {
        const stubs = await runScript(`${file}:42`);

        assert.deepStrictEqual(stubs.isReactNativeProject.args, [
            [nestedDir],
            [sourceDir],
            [projectRoot],
        ]);
        assert.deepStrictEqual(stubs.getAppLauncherByProjectRootPath.args, [[projectRoot]]);
        assert.deepStrictEqual(stubs.openFileAtLocation.args, [[file, 42]]);
    });

    test("opens the file at line 1 when the line number is omitted", async function () {
        const stubs = await runScript(file);

        assert.deepStrictEqual(stubs.openFileAtLocation.args, [[file, 1]]);
    });

    test("uses the explicit workspace without searching parent directories", async function () {
        const workspace = path.resolve("explicit-workspace");
        const stubs = await runScript(workspace, `${file}:17`);

        Sinon.assert.notCalled(stubs.isReactNativeProject);
        assert.deepStrictEqual(stubs.getAppLauncherByProjectRootPath.args, [[workspace]]);
        assert.deepStrictEqual(stubs.openFileAtLocation.args, [[file, 17]]);
    });
});
