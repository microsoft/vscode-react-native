// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT license. See LICENSE file in the project root for details.

import assert = require("assert");
import * as path from "path";
import * as fs from "fs";
import * as vscode from "vscode";
import * as semver from "semver";
import { ErrorHelper } from "../../common/error/errorHelper";
import { InternalErrorCode } from "../../common/error/internalErrorCode";
import { FileSystem } from "../../common/node/fileSystem";
import { ProjectVersionHelper } from "../../common/projectVersionHelper";
import { OutputChannelLogger } from "../log/OutputChannelLogger";
import { CommandExecutor } from "../../common/commandExecutor";
import { AppLauncher } from "../appLauncher";
import { Command } from "./util/command";

const logger = OutputChannelLogger.getMainChannel();
const JSC_SETUP_URL = "https://github.com/react-native-community/javascriptcore#installation";
// The `:hermes_enabled` conditions in the Podfile templates of Expo (SDK 48 to 58) and React Native (0.68, 0.69, 0.71 and 0.72)
const TEMPLATE_HERMES_VALUE =
    /(?:podfile_properties\['expo\.jsEngine'] +== +nil +\|\| +podfile_properties\['expo\.jsEngine'] +== +'hermes'|flags\[:hermes_enabled])(?=[\t ]*,?[\t ]*(?:#[^\n]*)?\r?(?:\n|$))/
        .source;

export class EnableHermes extends Command {
    codeName = "hermesEnable";
    label = "Enable Hermes";
    error = ErrorHelper.getInternalError(InternalErrorCode.FailedToEnableHermes);
    private nodeFileSystem = new FileSystem();

    async baseFn(): Promise<void> {
        assert(this.project);
        const type = await vscode.window.showQuickPick(["Android", "iOS"], {
            placeHolder: "Select type for mobile OS",
        });
        if (type === undefined) {
            return;
        }

        const isHermesEnabled = await vscode.window.showQuickPick(["true", "false"], {
            placeHolder: "Whether to enable Hermes",
        });
        if (isHermesEnabled === undefined) {
            return;
        }

        const projectRoot = this.project.getPackager().getProjectPath();

        if (isHermesEnabled === "false") {
            const nodeModulesRoot = this.project.getOrUpdateNodeModulesRoot();
            const { reactNativeVersion } =
                await ProjectVersionHelper.getReactNativePackageVersionsFromNodeModules(
                    nodeModulesRoot,
                );
            if (!semver.valid(reactNativeVersion)) {
                throw new Error(
                    `Cannot disable Hermes: unable to determine the React Native version (${reactNativeVersion}).`,
                );
            }
            if (
                ProjectVersionHelper.isCanaryVersion(reactNativeVersion) ||
                semver.gte(reactNativeVersion, "0.81.0")
            ) {
                const action = "Open JSC setup instructions";
                const selected = await vscode.window.showWarningMessage(
                    "Disabling Hermes for React Native 0.81 or later or canary builds requires the community JavaScriptCore package and native configuration. No files were changed; follow the setup instructions to switch manually.",
                    action,
                );
                if (selected === action) {
                    await vscode.env.openExternal(vscode.Uri.parse(JSC_SETUP_URL));
                }
                return;
            }
        }

        if (type === "iOS") {
            const podfilePath = path.join(projectRoot, "ios", "Podfile");
            if (!projectRoot || !fs.existsSync(podfilePath)) {
                logger.warning("Podfile not found");
                return;
            }

            const podfileContent = fs.readFileSync(podfilePath, "utf-8");
            const hermesMatches = podfileContent.match(/#?\s*:hermes_enabled\s*=>\s*(\w*)/);
            const regex = /(use_react_native!\s*\([^)]*?)(\n\s*\))/;
            const rnMatches = podfileContent.match(regex);
            const nodeModulesRoot: string =
                AppLauncher.getNodeModulesRootByProjectPath(projectRoot);
            const commandExecutor = new CommandExecutor(
                nodeModulesRoot,
                `${projectRoot}/ios`,
                logger,
            );

            if (hermesMatches && !hermesMatches[0].startsWith("#")) {
                if (hermesMatches[1] === isHermesEnabled) return;
                const updatedHermes = podfileContent.replace(
                    new RegExp(`:hermes_enabled\\s*=>\\s*(?:${TEMPLATE_HERMES_VALUE}|\\w+)`),
                    `:hermes_enabled => ${isHermesEnabled}`,
                );
                await this.nodeFileSystem.writeFile(podfilePath, updatedHermes);
                await commandExecutor.spawn("pod", ["install"]);
            } else if (rnMatches) {
                let content = rnMatches[1];
                const closing = rnMatches[2];

                if (!content.trim().endsWith(",")) {
                    content += ",";
                }
                content += `\n    :hermes_enabled => ${isHermesEnabled}`;
                const newData = podfileContent.replace(regex, content + closing);
                await this.nodeFileSystem.writeFile(podfilePath, newData);
                await commandExecutor.spawn("pod", ["install"]);
            }
        }
        if (type === "Android") {
            const gradleFilePath = path.join(projectRoot, "android", "gradle.properties");
            if (!projectRoot || !fs.existsSync(gradleFilePath)) {
                logger.warning("gradle.properties file not found");
                return;
            }

            const gradleFileContent = fs.readFileSync(gradleFilePath, "utf-8");
            const hermesMatches = gradleFileContent.match(
                /^([\t ]*)(#\s*)?hermesEnabled\s*=\s*\w*/m,
            );
            if (hermesMatches && !hermesMatches[2]) {
                const updatedHermes = gradleFileContent.replace(
                    /^([\t ]*)hermesEnabled\s*=\s*\w*/m,
                    `$1hermesEnabled=${isHermesEnabled}`,
                );
                await this.nodeFileSystem.writeFile(gradleFilePath, updatedHermes);
            } else {
                const updatedGradle = `${gradleFileContent} \nhermesEnabled=${isHermesEnabled}`;
                await this.nodeFileSystem.writeFile(gradleFilePath, updatedGradle);
            }
        }
    }
}
