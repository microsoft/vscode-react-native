// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT license. See LICENSE file in the project root for details.

import assert = require("assert");
import { EventEmitter } from "events";
import Sinon = require("sinon");
import proxyquire = require("proxyquire");
import type { sendMessageToMetro } from "../../../src/extension/commands/util";

suite("reloadAppCommand", function () {
    function createCommandModule(sendMessage: typeof sendMessageToMetro) {
        class FakeCommand {
            static formInstance(): any {
                return new this();
            }
        }

        const module = proxyquire.noCallThru()("../../../src/extension/commands/reloadApp", {
            "./util": {
                sendMessageToMetro: sendMessage,
            },
            "./util/command": {
                Command: FakeCommand,
            },
        }) as typeof import("../../../src/extension/commands/reloadApp");

        return module.ReloadApp;
    }

    test("should send the reload message to Metro for the current project", async function () {
        const sendMessageToMetroStub = Sinon.stub().returns(Promise.resolve());
        const ReloadApp = createCommandModule(sendMessageToMetroStub);
        const command = ReloadApp.formInstance();
        const project = {};
        (command as any).project = project;

        await command.baseFn();

        assert.strictEqual(sendMessageToMetroStub.calledWithExactly("reload", project), true);
    });

    test("should propagate errors from Metro", async function () {
        const error = new Error("Metro connection failed");
        const sendMessageToMetroStub = Sinon.stub().returns(Promise.reject(error));
        const ReloadApp = createCommandModule(sendMessageToMetroStub);
        const command = ReloadApp.formInstance();
        (command as any).project = {};

        await assert.rejects(() => command.baseFn(), error);
    });

    test("should tell the user to start Metro when the configured port refuses a connection", async function () {
        const socket = new EventEmitter();
        const FakeWebSocket = Sinon.stub().returns(socket);
        const port = 8093;
        const util = proxyquire.noCallThru()("../../../src/extension/commands/util", {
            ws: FakeWebSocket,
            "../../generalPlatform": {},
            "../../settingsHelper": {
                SettingsHelper: { getPackagerPort: () => port },
            },
        }) as typeof import("../../../src/extension/commands/util");
        const command = createCommandModule(util.sendMessageToMetro).formInstance();
        Object.assign(command, {
            project: { getWorkspaceFolderUri: () => ({ fsPath: "project" }) },
        });

        const result = command.baseFn();
        assert.deepStrictEqual(FakeWebSocket.args, [[`ws://localhost:${port}/message`]]);
        socket.emit("error", new Error("connect ECONNREFUSED"));

        await assert.rejects(result, {
            message: /Could not connect to Metro on port 8093\..*Start Packager.*ECONNREFUSED/,
        });
    });
});
