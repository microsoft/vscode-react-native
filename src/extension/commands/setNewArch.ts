// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT license. See LICENSE file in the project root for details.

import assert = require("assert");
import * as path from "path";
import * as fs from "fs";
import * as semver from "semver";
import * as vscode from "vscode";
import * as nls from "vscode-nls";
import { ErrorHelper } from "../../common/error/errorHelper";
import { InternalErrorCode } from "../../common/error/internalErrorCode";
import { FileSystem } from "../../common/node/fileSystem";
import { Package } from "../../common/node/package";
import { OutputChannelLogger } from "../log/OutputChannelLogger";
import { CommandExecutor } from "../../common/commandExecutor";
import { AppLauncher } from "../appLauncher";
import { Command } from "./util/command";

nls.config({
    messageFormat: nls.MessageFormat.bundle,
    bundleFormat: nls.BundleFormat.standalone,
})();
const localize = nls.loadMessageBundle();
const logger = OutputChannelLogger.getMainChannel();

export class SetNewArch extends Command {
    codeName = "setNewArch";
    label = "Set React Native New Architecture";
    error = ErrorHelper.getInternalError(InternalErrorCode.FailedToSetNewArch);
    private nodeFileSystem = new FileSystem();

    async baseFn(): Promise<void> {
        const project = this.project;
        assert(project);
        const type = await vscode.window.showQuickPick(["Android", "iOS"], {
            placeHolder: "Select type for mobile OS",
        });
        if (type === undefined) return;
        const isNewArchEnabled = await vscode.window.showQuickPick(["true", "false"], {
            placeHolder: "Whether to enable New Architecture",
        });
        if (isNewArchEnabled === undefined) return;
        if (isNewArchEnabled === "false") {
            const nodeModulesRoot = project.getOrUpdateNodeModulesRoot();
            const version = await new Package(nodeModulesRoot).getPackageVersionFromNodeModules(
                "react-native",
            );
            if (!semver.valid(version)) {
                void vscode.window.showWarningMessage(
                    localize(
                        "SetNewArchInvalidReactNativeVersion",
                        "Cannot disable the New Architecture because the installed React Native version could not be determined.",
                    ),
                );
                return;
            }
            if (semver.gte(version, "0.82.0")) {
                void vscode.window.showWarningMessage(
                    localize(
                        "SetNewArchCannotDisable",
                        "The New Architecture cannot be disabled in React Native 0.82 or later.",
                    ),
                    { modal: true },
                );
                return;
            }
        }

        const projectRoot = project.getPackager().getProjectPath();
        if (type === "iOS") {
            if (!projectRoot) {
                logger.warning("Project root not found");
                return;
            }

            const podfilePath = path.join(projectRoot, "ios", "Podfile");
            if (!fs.existsSync(podfilePath)) {
                logger.warning("Podfile not found");
                return;
            }

            let podfileContent = fs.readFileSync(podfilePath, "utf-8");

            const nodeModulesRoot: string =
                AppLauncher.getNodeModulesRootByProjectPath(projectRoot);
            const commandExecutor = new CommandExecutor(
                nodeModulesRoot,
                `${projectRoot}/ios`,
                logger,
            );
            const editLine = "ENV['RCT_NEW_ARCH_ENABLED'] = '0'";
            if (isNewArchEnabled === "true" && podfileContent.includes(editLine)) {
                const lines = podfileContent.split("\n");
                const filteredLines = lines.filter(line => line.trim() !== editLine);
                podfileContent = filteredLines.join("\n");
                await this.nodeFileSystem.writeFile(podfilePath, podfileContent);
                await commandExecutor.spawn("pod", ["install"]);
            }
            if (isNewArchEnabled === "false") {
                if (!podfileContent.includes(editLine)) {
                    podfileContent = `${editLine}\n${podfileContent}`;
                    await this.nodeFileSystem.writeFile(podfilePath, podfileContent);
                    await commandExecutor.spawn("pod", ["install"]);
                }
            }
        }
        if (type === "Android") {
            const gradleFilePath = path.join(projectRoot, "android", "gradle.properties");
            if (!projectRoot || !fs.existsSync(gradleFilePath)) {
                logger.warning("gradle.properties file not found");
                return;
            }

            const gradleFileContent = fs.readFileSync(gradleFilePath, "utf-8");
            const lines = gradleFileContent.split(/(\r?\n)/);
            let updatedGradle: string | undefined;
            // The last active property takes precedence in Gradle properties files.
            for (let index = lines.length - 1; index >= 0; index--) {
                const archMatch = lines[index].match(
                    /^([\t ]*newArchEnabled[\t ]*=[\t ]*).*?([\t ]*)$/,
                );
                if (archMatch) {
                    lines[index] = `${archMatch[1]}${isNewArchEnabled}${archMatch[2]}`;
                    updatedGradle = lines.join("");
                    break;
                }
            }

            if (updatedGradle === undefined) {
                const eol = gradleFileContent.match(/\r?\n/)?.[0] || "\n";
                const separator =
                    gradleFileContent.length === 0 || gradleFileContent.endsWith("\n") ? "" : eol;
                updatedGradle = `${gradleFileContent}${separator}newArchEnabled=${isNewArchEnabled}`;
            }
            await this.nodeFileSystem.writeFile(gradleFilePath, updatedGradle);
        }
    }
}
