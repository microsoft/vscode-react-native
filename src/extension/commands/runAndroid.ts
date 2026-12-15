// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT license. See LICENSE file in the project root for details.

import assert = require("assert");
import { CancellationError } from "vscode";
import { ErrorHelper } from "../../common/error/errorHelper";
import { InternalErrorCode } from "../../common/error/internalErrorCode";
import { ProjectVersionHelper } from "../../common/projectVersionHelper";
import { TargetPlatformHelper } from "../../common/targetPlatformHelper";
import { AndroidPlatform } from "../android/androidPlatform";
import { AppLauncher } from "../appLauncher";
import { TargetType } from "../generalPlatform";
import { PlatformType } from "../launchArgs";
import { getRunOptions } from "./util";
import { ReactNativeCommand } from "./util/reactNativeCommand";

abstract class RunAndroid extends ReactNativeCommand {
    error = ErrorHelper.getInternalError(InternalErrorCode.FailedToRunOnAndroid);

    async onBeforeExecute(): Promise<void> {
        await super.onBeforeExecute();
        assert(this.project);
        const nodeModulesRoot = this.project.getOrUpdateNodeModulesRoot();
        const versions = await ProjectVersionHelper.getReactNativePackageVersionsFromNodeModules(
            nodeModulesRoot,
        );
        this.project.setReactNativeVersions(versions);
        TargetPlatformHelper.checkTargetPlatformSupport(PlatformType.Android);
    }
}

export class RunAndroidDevice extends RunAndroid {
    codeName = "runAndroidDevice";
    label = "Run Android on Device";

    async baseFn(): Promise<void> {
        assert(this.project);
        await runAndroid(TargetType.Device, this.project);
    }
}

export class RunAndroidSimulator extends RunAndroid {
    codeName = "runAndroidSimulator";
    label = "Run Android on Emulator";

    async baseFn(): Promise<void> {
        assert(this.project);
        await runAndroid(TargetType.Simulator, this.project);
    }
}

async function runAndroid(target: TargetType, project: AppLauncher) {
    const platform = new AndroidPlatform(getRunOptions(project, PlatformType.Android, target), {
        packager: project.getPackager(),
    });

    try {
        await platform.resolveMobileTarget(target, { throwOnCancel: true });
    } catch (error) {
        if (error instanceof CancellationError) {
            return;
        }
        throw error;
    }
    await platform.beforeStartPackager();
    await platform.startPackager();
    await platform.runApp(true);
    await platform.disableJSDebuggingMode();
}
