// Copyright (c) Microsoft Corporation. All rights reserved.
// Licensed under the MIT license. See LICENSE file in the project root for details.

import assert = require("assert");
import Sinon = require("sinon");
import { PromiseUtil } from "../../src/common/node/promise";

suite("PromiseUtil", function () {
    suite("waitUntil", function () {
        test("should not start polling after the initial condition rejects", async function () {
            const setIntervalStub = Sinon.stub(global, "setInterval");
            try {
                const error = new Error("Initial check failed");

                await assert.rejects(
                    PromiseUtil.waitUntil(() => Promise.reject(error), 1000, 10000),
                    (actual: unknown) => actual === error,
                );

                assert.strictEqual(setIntervalStub.called, false);
            } finally {
                setIntervalStub.restore();
            }
        });

        test("should not start polling if the initial condition returns after timeout", async function () {
            const clock = Sinon.useFakeTimers();
            const setIntervalStub = Sinon.stub(global, "setInterval");
            try {
                let completeCondition!: (result: string | null) => void;
                const wait = PromiseUtil.waitUntil(
                    () =>
                        new Promise<string | null>(resolve => {
                            completeCondition = resolve;
                        }),
                    1000,
                    100,
                );

                clock.tick(100);
                assert.strictEqual(await wait, null);

                completeCondition(null);
                for (let i = 0; i < 5; i++) {
                    await Promise.resolve();
                }

                assert.strictEqual(setIntervalStub.called, false);
            } finally {
                setIntervalStub.restore();
                clock.restore();
            }
        });
    });
});
