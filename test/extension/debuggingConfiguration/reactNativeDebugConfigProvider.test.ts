// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT license. See LICENSE file in the project root for details.

import assert = require("assert");
import Sinon = require("sinon");
import proxyquire = require("proxyquire");
import * as vscode from "vscode";
import { PlatformType } from "../../../src/extension/launchArgs";
import {
    BROWSER_TYPES,
    DEBUG_TYPES,
} from "../../../src/extension/debuggingConfiguration/debugConfigTypesAndConstants";
import {
    IQuickPickParameters,
    MultiStepInput,
} from "../../../src/extension/debuggingConfiguration/multiStepInput";
import { ReactNativeDebugConfigProvider } from "../../../src/extension/debuggingConfiguration/reactNativeDebugConfigProvider";

suite("ReactNativeDebugConfigProvider", function () {
    function createProvider(reactNativeVersion: string) {
        const showErrorMessage = Sinon.stub();
        const module = proxyquire.noCallThru()(
            "../../../src/extension/debuggingConfiguration/reactNativeDebugConfigProvider",
            {
                vscode: { window: { showErrorMessage } },
                "../../common/projectVersionHelper": {
                    ProjectVersionHelper: {
                        tryToGetRNSemverValidVersionsFromProjectPackage: async () => ({
                            reactNativeVersion,
                        }),
                        generateAllAdditionalPackages: () => [],
                        isVersionError: (version: string) => version.includes("error"),
                    },
                },
                "../settingsHelper": {
                    SettingsHelper: {
                        getReactNativeProjectRoot: (rootPath: string) => rootPath,
                    },
                },
            },
        ) as typeof import("../../../src/extension/debuggingConfiguration/reactNativeDebugConfigProvider");

        return { provider: new module.ReactNativeDebugConfigProvider(), showErrorMessage };
    }

    test("shows accurate progress in the Expo Web debug wizard", async function () {
        const provider = new ReactNativeDebugConfigProvider();
        const selections = [
            "Debug application",
            "ExpoWeb",
            "Edge",
            "Application in direct mode(Hermes)",
        ];
        const progress: Array<[number | undefined, number | undefined]> = [];
        const showQuickPick = Sinon.stub(
            MultiStepInput.prototype,
            "showQuickPick",
            async ({ items, step, totalSteps }: IQuickPickParameters<vscode.QuickPickItem>) => {
                const label = selections[progress.length];
                progress.push([step, totalSteps]);
                const selection = items.find(item => item.label === label);
                assert.ok(selection, `Expected quick pick option: ${label}`);
                return selection;
            },
        );

        try {
            const config = await provider.provideDebugConfigurationSequentially(undefined);

            assert.deepStrictEqual(progress, [
                [undefined, undefined],
                [1, undefined],
                [2, 3],
                [3, 3],
            ]);
            assert.strictEqual(config?.platform, PlatformType.ExpoWeb);
            assert.strictEqual(config?.browserTarget, BROWSER_TYPES.Edge);
            assert.strictEqual(config?.type, DEBUG_TYPES.REACT_NATIVE_DIRECT);
            assert.strictEqual(config?.url, "http://localhost:8081");
        } finally {
            showQuickPick.restore();
        }
    });

    for (const platform of [PlatformType.Android, PlatformType.iOS]) {
        test(`blocks legacy ${platform} debugging on React Native 0.79+`, async function () {
            const { provider, showErrorMessage } = createProvider("0.79.0");
            const config = {
                name: "test",
                type: DEBUG_TYPES.REACT_NATIVE,
                request: "launch",
                platform,
            };
            const folder = { name: "test", index: 0, uri: vscode.Uri.file("test") };

            assert.strictEqual(await provider.resolveDebugConfiguration(folder, config), null);
            assert.strictEqual(showErrorMessage.calledOnce, true);
        });
    }

    test("keeps legacy debugging available on older React Native versions", async function () {
        const { provider, showErrorMessage } = createProvider("0.78.0");
        const config = {
            name: "test",
            type: DEBUG_TYPES.REACT_NATIVE,
            request: "launch",
            platform: PlatformType.Android,
        };
        const folder = { name: "test", index: 0, uri: vscode.Uri.file("test") };

        assert.strictEqual(await provider.resolveDebugConfiguration(folder, config), config);
        assert.strictEqual(showErrorMessage.called, false);
    });

    test("does not block run-only configurations", async function () {
        const { provider, showErrorMessage } = createProvider("0.79.0");
        const config = {
            name: "test",
            type: DEBUG_TYPES.REACT_NATIVE,
            request: "launch",
            platform: PlatformType.Android,
            enableDebug: false,
        };
        const folder = { name: "test", index: 0, uri: vscode.Uri.file("test") };

        assert.strictEqual(await provider.resolveDebugConfiguration(folder, config), config);
        assert.strictEqual(showErrorMessage.called, false);
    });
});
