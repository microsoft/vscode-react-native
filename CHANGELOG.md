## Unreleased

- Fix React Native debugger connections and normalize the Expo inspector WebSocket origin [#2995](https://github.com/microsoft/vscode-react-native/pull/2995) [#3111](https://github.com/microsoft/vscode-react-native/pull/3111)
- Fix Hermes target discovery when attaching with Node Inspector and preserve an explicitly configured port for Direct iOS attach [#3010](https://github.com/microsoft/vscode-react-native/pull/3010) [#3089](https://github.com/microsoft/vscode-react-native/pull/3089)
- Fix debug configuration insertion in JSON files containing comments and validate debug ports and configuration object values [#3072](https://github.com/microsoft/vscode-react-native/pull/3072) [#3108](https://github.com/microsoft/vscode-react-native/pull/3108) [#3094](https://github.com/microsoft/vscode-react-native/pull/3094)
- Fix Metro startup on Windows when path casing differs, clear stale process references, and improve termination error logging [#3027](https://github.com/microsoft/vscode-react-native/pull/3027) [#3071](https://github.com/microsoft/vscode-react-native/pull/3071) [#3009](https://github.com/microsoft/vscode-react-native/pull/3009)
- Improve clean restart packager progress reporting and use asynchronous cache deletion [#3064](https://github.com/microsoft/vscode-react-native/pull/3064) [#3051](https://github.com/microsoft/vscode-react-native/pull/3051)
- Fix Android build variants with newer React Native CLI versions and ignore commented application IDs [#3058](https://github.com/microsoft/vscode-react-native/pull/3058) [#3103](https://github.com/microsoft/vscode-react-native/pull/3103)
- Fix Android Hermes detection for modern Gradle configurations and comments; avoid redundant iOS pod installation when the Hermes setting is unchanged [#3057](https://github.com/microsoft/vscode-react-native/pull/3057) [#3005](https://github.com/microsoft/vscode-react-native/pull/3005) [#3054](https://github.com/microsoft/vscode-react-native/pull/3054)
- Fix Android New Architecture property updates and stop Hermes and New Architecture commands when platform selection is cancelled [#3045](https://github.com/microsoft/vscode-react-native/pull/3045) [#3029](https://github.com/microsoft/vscode-react-native/pull/3029) [#3048](https://github.com/microsoft/vscode-react-native/pull/3048)
- Preserve LogCat argument arrays, including entries containing spaces [#3104](https://github.com/microsoft/vscode-react-native/pull/3104)
- Fix Expo Go installation on the selected Android device, handle cancellation, and preserve download and installation error details [#3074](https://github.com/microsoft/vscode-react-native/pull/3074) [#3028](https://github.com/microsoft/vscode-react-native/pull/3028) [#3060](https://github.com/microsoft/vscode-react-native/pull/3060)
- Recognize Expo projects with native directories when launching Expo Web [#3117](https://github.com/microsoft/vscode-react-native/pull/3117)
- Fix EAS CLI resolution and configuration paths, and use the project slug when opening the EAS project page [#3077](https://github.com/microsoft/vscode-react-native/pull/3077) [#3070](https://github.com/microsoft/vscode-react-native/pull/3070) [#3061](https://github.com/microsoft/vscode-react-native/pull/3061)
- Run React Native Doctor in an interactive terminal task, preserve Expo Doctor error output, and report development environment detection warnings [#3081](https://github.com/microsoft/vscode-react-native/pull/3081) [#3014](https://github.com/microsoft/vscode-react-native/pull/3014) [#3080](https://github.com/microsoft/vscode-react-native/pull/3080)
- Check for a Podfile before reading it and avoid duplicate install pods error messages [#3092](https://github.com/microsoft/vscode-react-native/pull/3092) [#3034](https://github.com/microsoft/vscode-react-native/pull/3034)
- Fix Network Inspector JSON formatting for blank lines and ensure it can stop and clean up even when the project is unavailable or stopping fails [#3101](https://github.com/microsoft/vscode-react-native/pull/3101) [#3096](https://github.com/microsoft/vscode-react-native/pull/3096) [#3098](https://github.com/microsoft/vscode-react-native/pull/3098)
- Stop polling after an error or timeout [#3121](https://github.com/microsoft/vscode-react-native/pull/3121)
- Security improvements and dependency updates:
  - Update `minimatch`, `glob`, `cross-spawn`, `serialize-javascript`, `fast-uri`, `@azure/msal-node`, `ip-address`, `markdown-it`, and `qs`, including smoke test dependencies [#3131](https://github.com/microsoft/vscode-react-native/pull/3131) [#3128](https://github.com/microsoft/vscode-react-native/pull/3128) [#3125](https://github.com/microsoft/vscode-react-native/pull/3125) [#3124](https://github.com/microsoft/vscode-react-native/pull/3124) [#3122](https://github.com/microsoft/vscode-react-native/pull/3122) [#3119](https://github.com/microsoft/vscode-react-native/pull/3119) [#3025](https://github.com/microsoft/vscode-react-native/pull/3025) [#3023](https://github.com/microsoft/vscode-react-native/pull/3023) [#3021](https://github.com/microsoft/vscode-react-native/pull/3021) [#3019](https://github.com/microsoft/vscode-react-native/pull/3019) [#3015](https://github.com/microsoft/vscode-react-native/pull/3015) [#3012](https://github.com/microsoft/vscode-react-native/pull/3012) [#3039](https://github.com/microsoft/vscode-react-native/pull/3039) [#3042](https://github.com/microsoft/vscode-react-native/pull/3042)
  - Replace `source-map-resolve` with a maintained alias [#2900](https://github.com/microsoft/vscode-react-native/pull/2900)
- Internal changes:
  - Add tests for debug configuration insertion, launch JSON completion, entry point handling, output verification, and Stop Packager error propagation [#2999](https://github.com/microsoft/vscode-react-native/pull/2999) [#3093](https://github.com/microsoft/vscode-react-native/pull/3093) [#3095](https://github.com/microsoft/vscode-react-native/pull/3095) [#3047](https://github.com/microsoft/vscode-react-native/pull/3047) [#3090](https://github.com/microsoft/vscode-react-native/pull/3090) [#3109](https://github.com/microsoft/vscode-react-native/pull/3109)
  - Improve CDP message types and refactor Expo Web launch handling [#3000](https://github.com/microsoft/vscode-react-native/pull/3000) [#3075](https://github.com/microsoft/vscode-react-native/pull/3075)
  - Improve VSIX smoke testing, stabilize the Network Inspector smoke test, and omit registry URLs from the smoke test lockfile [#2996](https://github.com/microsoft/vscode-react-native/pull/2996) [#3001](https://github.com/microsoft/vscode-react-native/pull/3001) [#3003](https://github.com/microsoft/vscode-react-native/pull/3003) [#3102](https://github.com/microsoft/vscode-react-native/pull/3102) [#2893](https://github.com/microsoft/vscode-react-native/pull/2893)
  - Update README configuration examples and smoke test documentation [#3115](https://github.com/microsoft/vscode-react-native/pull/3115) [#3023](https://github.com/microsoft/vscode-react-native/pull/3023)

## 1.14.2

- Fix EAS configuration error handling [#2974](https://github.com/microsoft/vscode-react-native/pull/2974)
- Fix debugger endpoint URL validation and retry handling [#2964](https://github.com/microsoft/vscode-react-native/pull/2964) [#2937](https://github.com/microsoft/vscode-react-native/pull/2937)
- Validate the port input used by the kill-port command [#2966](https://github.com/microsoft/vscode-react-native/pull/2966)
- Fix source map read error propagation [#2958](https://github.com/microsoft/vscode-react-native/pull/2958)
- Prevent duplicate error telemetry [#2960](https://github.com/microsoft/vscode-react-native/pull/2960)
- Fix a clean restart packager process race [#2939](https://github.com/microsoft/vscode-react-native/pull/2939)
- Fix install pods command execution [#2961](https://github.com/microsoft/vscode-react-native/pull/2961)
- Preserve existing falsy environment variable values [#2874](https://github.com/microsoft/vscode-react-native/pull/2874)
- Fix device tracker polling retries and handle missing application launchers [#2872](https://github.com/microsoft/vscode-react-native/pull/2872) [#2868](https://github.com/microsoft/vscode-react-native/pull/2868)
- Fix Expo download stream handling [#2889](https://github.com/microsoft/vscode-react-native/pull/2889)
- Improve iOS device detection by checking `idb` availability first [#2843](https://github.com/microsoft/vscode-react-native/pull/2843)
- Fix extension activation circular dependencies [#2847](https://github.com/microsoft/vscode-react-native/pull/2847)
- Harden workspace trust handling and cleanup through symlinks [#2977](https://github.com/microsoft/vscode-react-native/pull/2977)
- Security improvements and dependency updates:
  - Address `js-yaml`, `adm-zip`, `fast-uri`, `decode-uri-component`, `brace-expansion`, and `shell-quote` vulnerabilities [#2970](https://github.com/microsoft/vscode-react-native/pull/2970) [#2926](https://github.com/microsoft/vscode-react-native/pull/2926) [#2923](https://github.com/microsoft/vscode-react-native/pull/2923) [#2922](https://github.com/microsoft/vscode-react-native/pull/2922) [#2911](https://github.com/microsoft/vscode-react-native/pull/2911) [#2905](https://github.com/microsoft/vscode-react-native/pull/2905) [#2879](https://github.com/microsoft/vscode-react-native/pull/2879) [#2870](https://github.com/microsoft/vscode-react-native/pull/2870) [#2822](https://github.com/microsoft/vscode-react-native/pull/2822) [#2819](https://github.com/microsoft/vscode-react-native/pull/2819) [#2817](https://github.com/microsoft/vscode-react-native/pull/2817) [#2815](https://github.com/microsoft/vscode-react-native/pull/2815)
  - Bump runtime and development dependencies, including `ip-address`, `markdown-it`, `browserslist`, `tar`, `linkify-it`, `brace-expansion`, and `shell-quote` [#2987](https://github.com/microsoft/vscode-react-native/pull/2987) [#2984](https://github.com/microsoft/vscode-react-native/pull/2984) [#2982](https://github.com/microsoft/vscode-react-native/pull/2982) [#2978](https://github.com/microsoft/vscode-react-native/pull/2978) [#2979](https://github.com/microsoft/vscode-react-native/pull/2979) [#2972](https://github.com/microsoft/vscode-react-native/pull/2972) [#2908](https://github.com/microsoft/vscode-react-native/pull/2908) [#2808](https://github.com/microsoft/vscode-react-native/pull/2808) [#2807](https://github.com/microsoft/vscode-react-native/pull/2807) [#2824](https://github.com/microsoft/vscode-react-native/pull/2824) [#2823](https://github.com/microsoft/vscode-react-native/pull/2823) [#2806](https://github.com/microsoft/vscode-react-native/pull/2806) [#2805](https://github.com/microsoft/vscode-react-native/pull/2805) [#2798](https://github.com/microsoft/vscode-react-native/pull/2798)
- Internal changes:
  - Add unit and smoke test coverage for React Native, Expo, EAS, simulator, packager, LogCat, Network Inspector, and debugger commands [#2956](https://github.com/microsoft/vscode-react-native/pull/2956) [#2955](https://github.com/microsoft/vscode-react-native/pull/2955) [#2954](https://github.com/microsoft/vscode-react-native/pull/2954) [#2953](https://github.com/microsoft/vscode-react-native/pull/2953) [#2935](https://github.com/microsoft/vscode-react-native/pull/2935) [#2936](https://github.com/microsoft/vscode-react-native/pull/2936) [#2897](https://github.com/microsoft/vscode-react-native/pull/2897) [#2896](https://github.com/microsoft/vscode-react-native/pull/2896) [#2890](https://github.com/microsoft/vscode-react-native/pull/2890) [#2888](https://github.com/microsoft/vscode-react-native/pull/2888) [#2883](https://github.com/microsoft/vscode-react-native/pull/2883) [#2857](https://github.com/microsoft/vscode-react-native/pull/2857) [#2853](https://github.com/microsoft/vscode-react-native/pull/2853) [#2844](https://github.com/microsoft/vscode-react-native/pull/2844) [#2842](https://github.com/microsoft/vscode-react-native/pull/2842) [#2841](https://github.com/microsoft/vscode-react-native/pull/2841) [#2837](https://github.com/microsoft/vscode-react-native/pull/2837) [#2832](https://github.com/microsoft/vscode-react-native/pull/2832) [#2831](https://github.com/microsoft/vscode-react-native/pull/2831) [#2804](https://github.com/microsoft/vscode-react-native/pull/2804) [#2801](https://github.com/microsoft/vscode-react-native/pull/2801) [#2796](https://github.com/microsoft/vscode-react-native/pull/2796) [#2795](https://github.com/microsoft/vscode-react-native/pull/2795) [#2790](https://github.com/microsoft/vscode-react-native/pull/2790) [#2777](https://github.com/microsoft/vscode-react-native/pull/2777)
  - Upgrade TypeScript tooling and synchronize VS Code types [#2767](https://github.com/microsoft/vscode-react-native/pull/2767) [#2920](https://github.com/microsoft/vscode-react-native/pull/2920)
  - Add standalone lint and format scripts and improve smoke test stability [#2906](https://github.com/microsoft/vscode-react-native/pull/2906) [#2917](https://github.com/microsoft/vscode-react-native/pull/2917) [#2902](https://github.com/microsoft/vscode-react-native/pull/2902) [#2884](https://github.com/microsoft/vscode-react-native/pull/2884)
  - Update documentation and test execution instructions [#2927](https://github.com/microsoft/vscode-react-native/pull/2927) [#2965](https://github.com/microsoft/vscode-react-native/pull/2965)

## 1.14.1

- Fix activation event for `reactNative.cleanRestartPackager` command [#2758](https://github.com/microsoft/vscode-react-native/pull/2758)
- Remove deprecated Publish to Expo Host command [#2762](https://github.com/microsoft/vscode-react-native/pull/2762)
- Fix Markdown table format in command palette docs [#2780](https://github.com/microsoft/vscode-react-native/pull/2780)
- Internal changes:
  - Add tests for `prebuild clean` command [#2770](https://github.com/microsoft/vscode-react-native/pull/2770)
  - Add idempotent tests for `setNewArch` command [#2761](https://github.com/microsoft/vscode-react-native/pull/2761)
  - Add lifecycle tests for Network Inspector manager [#2757](https://github.com/microsoft/vscode-react-native/pull/2757)
  - Add tests for Start Packager command flow [#2756](https://github.com/microsoft/vscode-react-native/pull/2756)
  - Add tests for Expo Hermes app.json handling [#2754](https://github.com/microsoft/vscode-react-native/pull/2754)
  - Add unit tests for `setNewArch` command [#2747](https://github.com/microsoft/vscode-react-native/pull/2747)
  - Add URL validation tests for `ScriptImporter` [#2744](https://github.com/microsoft/vscode-react-native/pull/2744)
  - Add validation and execution tests for Android container utility [#2724](https://github.com/microsoft/vscode-react-native/pull/2724)
  - Add tests for debugger endpoint helper [#2712](https://github.com/microsoft/vscode-react-native/pull/2712)
  - Stabilize smoke tests and CI pipeline execution [#2778](https://github.com/microsoft/vscode-react-native/pull/2778) [#2776](https://github.com/microsoft/vscode-react-native/pull/2776) [#2768](https://github.com/microsoft/vscode-react-native/pull/2768) [#2750](https://github.com/microsoft/vscode-react-native/pull/2750) [#2745](https://github.com/microsoft/vscode-react-native/pull/2745) [#2741](https://github.com/microsoft/vscode-react-native/pull/2741) [#2739](https://github.com/microsoft/vscode-react-native/pull/2739) [#2689](https://github.com/microsoft/vscode-react-native/pull/2689)
  - Bump dependencies and security overrides [#2735](https://github.com/microsoft/vscode-react-native/pull/2735) [#2732](https://github.com/microsoft/vscode-react-native/pull/2732) [#2730](https://github.com/microsoft/vscode-react-native/pull/2730) [#2721](https://github.com/microsoft/vscode-react-native/pull/2721) [#2720](https://github.com/microsoft/vscode-react-native/pull/2720) [#2719](https://github.com/microsoft/vscode-react-native/pull/2719)

## 1.14.0

- Refactor Network Inspector lifecycle into manager [#2616](https://github.com/microsoft/vscode-react-native/pull/2616)
- Handle packager port setting changes in status bar [#2629](https://github.com/microsoft/vscode-react-native/pull/2629)
- Fix sourcemap flattening when encountering null sections [#2617](https://github.com/microsoft/vscode-react-native/pull/2617) [#2652](https://github.com/microsoft/vscode-react-native/pull/2652)
- Remove deprecated `iosRelativeProjectPath` option [#2677](https://github.com/microsoft/vscode-react-native/pull/2677)
- Remove unused XDL deprecated fields from Expo [#2685](https://github.com/microsoft/vscode-react-native/pull/2685)
- Remove deprecated Publish to Expo Host command [#2752](https://github.com/microsoft/vscode-react-native/issues/2752)
- Security improvements:
  - Harden Network Inspector server binding and adb command execution [#2647](https://github.com/microsoft/vscode-react-native/pull/2647)
  - Harden Expo Go installer and command execution [#2654](https://github.com/microsoft/vscode-react-native/pull/2654)
  - Harden iOS device ID validation and idb command execution [#2657](https://github.com/microsoft/vscode-react-native/pull/2657)
  - Add destination path validation for certificate deployment [#2658](https://github.com/microsoft/vscode-react-native/pull/2658)
  - Add Origin header validation to CDP proxy WebSocket server [#2668](https://github.com/microsoft/vscode-react-native/pull/2668)
  - Bind debug adapter server to loopback address [#2669](https://github.com/microsoft/vscode-react-native/pull/2669)
  - Tighten remote source URL protocol regex [#2600](https://github.com/microsoft/vscode-react-native/pull/2600)
  - Add CFSClean Network Isolation Policy [#2693](https://github.com/microsoft/vscode-react-native/pull/2693)
- Internal changes:
  - Upgrade TypeScript compilation target [#2590](https://github.com/microsoft/vscode-react-native/pull/2590)
  - Upgrade dependencies [#2591](https://github.com/microsoft/vscode-react-native/pull/2591)
  - Remove Node 10 todo comments [#2592](https://github.com/microsoft/vscode-react-native/pull/2592)
  - Remove empty onChangeConfiguration handler [#2593](https://github.com/microsoft/vscode-react-native/pull/2593)
  - Detect VSIX packaging metadata anomalies as early as possible [#2598](https://github.com/microsoft/vscode-react-native/pull/2598)
  - Add file URI handling in VSIX build and remove focused test [#2601](https://github.com/microsoft/vscode-react-native/pull/2601)
  - Bump ip-address to 10.1.1 [#2620](https://github.com/microsoft/vscode-react-native/pull/2620)
  - Bump fast-uri to 3.1.2 [#2622](https://github.com/microsoft/vscode-react-native/pull/2622)
  - Add network inspector smoke test suite [#2624](https://github.com/microsoft/vscode-react-native/pull/2624)
  - Unify afterEach deduplication logic in smoke tests [#2632](https://github.com/microsoft/vscode-react-native/pull/2632)
  - Add network inspector manager unit tests [#2637](https://github.com/microsoft/vscode-react-native/pull/2637)
  - Bump multiple dependencies [#2639](https://github.com/microsoft/vscode-react-native/pull/2639)
  - Track TypeScript 7 beta compatibility [#2644](https://github.com/microsoft/vscode-react-native/pull/2644)
  - Add command palette smoke test coverage [#2646](https://github.com/microsoft/vscode-react-native/pull/2646)
  - Stabilize tip notification and experiment service tests [#2649](https://github.com/microsoft/vscode-react-native/pull/2649) [#2651](https://github.com/microsoft/vscode-react-native/pull/2651)
  - Bump qs to 6.15.2 [#2659](https://github.com/microsoft/vscode-react-native/pull/2659)
  - Upgrade uuid to 11.1.1 and fix security vulnerability in istanbul-lib-processinfo [#2661](https://github.com/microsoft/vscode-react-native/pull/2661) [#2673](https://github.com/microsoft/vscode-react-native/pull/2673)
  - Add network inspector command smoke tests [#2664](https://github.com/microsoft/vscode-react-native/pull/2664)
  - Fix mocha typing in smoke test [#2667](https://github.com/microsoft/vscode-react-native/pull/2667)
  - Add clean restart packager smoke tests [#2671](https://github.com/microsoft/vscode-react-native/pull/2671)
  - Bump tmp to 0.2.7 [#2674](https://github.com/microsoft/vscode-react-native/pull/2674)
  - Normalize unknown error handling in smoke tests [#2681](https://github.com/microsoft/vscode-react-native/pull/2681)
  - Add install pods smoke tests [#2682](https://github.com/microsoft/vscode-react-native/pull/2682)
  - Refactor smoke action bar tests to use packager helper [#2686](https://github.com/microsoft/vscode-react-native/pull/2686)
  - Add expo packager command smoke tests [#2691](https://github.com/microsoft/vscode-react-native/pull/2691)
  - Add security validation unit tests [#2698](https://github.com/microsoft/vscode-react-native/pull/2698)
  - Remove global npm installs for gulp and vsce in CI [#2701](https://github.com/microsoft/vscode-react-native/pull/2701)
  - Bump shell-quote to 1.8.4 [#2706](https://github.com/microsoft/vscode-react-native/pull/2706) [#2707](https://github.com/microsoft/vscode-react-native/pull/2707)

## 1.13.3

- Align Android launch command naming [#2580](https://github.com/microsoft/vscode-react-native/pull/2580)
- Improve packager status bar to display Metro port and connected device name [#2557](https://github.com/microsoft/vscode-react-native/pull/2557) [#2564](https://github.com/microsoft/vscode-react-native/pull/2564)
- Remove deprecated Element Inspector feature [#2561](https://github.com/microsoft/vscode-react-native/pull/2561)
- Update README with security dependency override guidance [#2582](https://github.com/microsoft/vscode-react-native/pull/2582)
- Internal changes:
  - Fix shell injection risk in macOS app termination [#2550](https://github.com/microsoft/vscode-react-native/pull/2550)
  - Fix packager test failure [#2559](https://github.com/microsoft/vscode-react-native/pull/2559)
  - Add smoke test for simplified log grammar and stabilize app launch [#2551](https://github.com/microsoft/vscode-react-native/pull/2551)
  - Explore and fix TypeScript 7 compatibility [#2543](https://github.com/microsoft/vscode-react-native/pull/2543)
  - Pin and upgrade serialize-javascript to non-vulnerable versions [#2539](https://github.com/microsoft/vscode-react-native/pull/2539) [#2541](https://github.com/microsoft/vscode-react-native/pull/2541) [#2576](https://github.com/microsoft/vscode-react-native/pull/2576) [#2578](https://github.com/microsoft/vscode-react-native/pull/2578)
  - Exclude auto-generated mochawesome test reports [#2583](https://github.com/microsoft/vscode-react-native/pull/2583)
  - Bump minimatch in /test/smoke [#2537](https://github.com/microsoft/vscode-react-native/pull/2537)
  - Bump tar in /test/smoke to 7.5.11 [#2547](https://github.com/microsoft/vscode-react-native/pull/2547) [#2554](https://github.com/microsoft/vscode-react-native/pull/2554)
  - Bump @tootallnate/once and @vscode/test-electron [#2545](https://github.com/microsoft/vscode-react-native/pull/2545)
  - Bump flatted from 3.1.1 to 3.4.2 [#2565](https://github.com/microsoft/vscode-react-native/pull/2565)
  - Bump picomatch from 2.2.3 to 2.3.2 [#2569](https://github.com/microsoft/vscode-react-native/pull/2569)
  - Bump brace-expansion to 5.0.5 [#2572](https://github.com/microsoft/vscode-react-native/pull/2572)
  - Bump lodash from 4.17.23 to 4.18.1 [#2585](https://github.com/microsoft/vscode-react-native/pull/2585) [#2588](https://github.com/microsoft/vscode-react-native/pull/2588)

## 1.13.2

- Add command to support Expo EAS workflow [#2432](https://github.com/microsoft/vscode-react-native/pull/2432)
- Improve and verify added launch/debug configuration in `launch.json` [#2442](https://github.com/microsoft/vscode-react-native/pull/2442) [#2424](https://github.com/microsoft/vscode-react-native/pull/2424)
- Add launch requests for Expo Go (Android & iOS) and Expo Web debugging [#2311](https://github.com/microsoft/vscode-react-native/pull/2311) [#2306](https://github.com/microsoft/vscode-react-native/pull/2306)
- Support pnpm package manager in debugging workflow [#2278](https://github.com/microsoft/vscode-react-native/pull/2278)
- Rename and clarify Expo related commands in command palette [#2382](https://github.com/microsoft/vscode-react-native/pull/2382)
- Improve Expo debugging websocket endpoint URL [#2396](https://github.com/microsoft/vscode-react-native/pull/2396)
- Update documentation for recent changes [#2445](https://github.com/microsoft/vscode-react-native/pull/2445)
- Fix translation errors in README [#2449](https://github.com/microsoft/vscode-react-native/pull/2449)
- Add command to install iOS pods for React Native project [#2520](https://github.com/microsoft/vscode-react-native/pull/2520)
- Add command to clean and restart React Native packager [#2482](https://github.com/microsoft/vscode-react-native/pull/2482)
- Improve CDP error message for Node.js version compatibility [#2467](https://github.com/microsoft/vscode-react-native/pull/2467)
- Fix Android package name resolution for projects with outdated setup [#2473](https://github.com/microsoft/vscode-react-native/pull/2473)
- Fix VS Code CLI parameter duplication during extension installation [#2468](https://github.com/microsoft/vscode-react-native/pull/2468)
- Internal changes:
  - Add smoke build to create VSIX file [#2436](https://github.com/microsoft/vscode-react-native/pull/2436)
  - Add VSIX smoke test case [#2439](https://github.com/microsoft/vscode-react-native/pull/2439)
  - Refactor smoke tests to use playwright & @vscode/test-electron [#2400](https://github.com/microsoft/vscode-react-native/pull/2400)
  - Bump tar-fs from 2.1.3 to 2.1.4 [#2425](https://github.com/microsoft/vscode-react-native/pull/2425)
  - Bump playwright from 1.55.0 to 1.55.1 in /test/smoke [#2431](https://github.com/microsoft/vscode-react-native/pull/2431)
  - Bump validator from 13.7.0 to 13.15.20 [#2435](https://github.com/microsoft/vscode-react-native/pull/2435)
  - Bump js-yaml from 4.1.0 to 4.1.1 [#2450](https://github.com/microsoft/vscode-react-native/pull/2450)
  - Bump glob in /test/smoke [#2453](https://github.com/microsoft/vscode-react-native/pull/2453)
  - Support bun script when calling vsce [#2456](https://github.com/microsoft/vscode-react-native/pull/2456)
  - Improve VSIX smoke build file handling [#2461](https://github.com/microsoft/vscode-react-native/pull/2461)
  - Add smoke test for clean restart packager command [#2489](https://github.com/microsoft/vscode-react-native/pull/2489)
  - Add .editorconfig for consistent cross-editor formatting [#2480](https://github.com/microsoft/vscode-react-native/pull/2480)
  - Refactor and stabilize extension and smoke tests [#2494](https://github.com/microsoft/vscode-react-native/pull/2494) [#2496](https://github.com/microsoft/vscode-react-native/pull/2496) [#2501](https://github.com/microsoft/vscode-react-native/pull/2501) [#2509](https://github.com/microsoft/vscode-react-native/pull/2509) [#2510](https://github.com/microsoft/vscode-react-native/pull/2510) [#2521](https://github.com/microsoft/vscode-react-native/pull/2521)
  - Bump validator from 13.15.20 to 13.15.23 [#2462](https://github.com/microsoft/vscode-react-native/pull/2462)
  - Bump qs from 6.10.3 to 6.14.2 [#2484](https://github.com/microsoft/vscode-react-native/pull/2484) [#2523](https://github.com/microsoft/vscode-react-native/pull/2523)
  - Bump lodash from 4.17.21 to 4.17.23 [#2503](https://github.com/microsoft/vscode-react-native/pull/2503) [#2504](https://github.com/microsoft/vscode-react-native/pull/2504)
  - Bump tar in /test/smoke to 7.5.8 [#2498](https://github.com/microsoft/vscode-react-native/pull/2498) [#2502](https://github.com/microsoft/vscode-react-native/pull/2502) [#2511](https://github.com/microsoft/vscode-react-native/pull/2511) [#2524](https://github.com/microsoft/vscode-react-native/pull/2524)
  - Bump webpack from 5.94.0 to 5.105.0 [#2518](https://github.com/microsoft/vscode-react-native/pull/2518)
  - Bump minimatch [#2529](https://github.com/microsoft/vscode-react-native/pull/2529)

## 1.13.1

- Add command for expo prebuild directories clean up [#2124](https://github.com/microsoft/vscode-react-native/pull/2124)
- Integrate expo prebuild to generate react-native app for android and ios platform [#2128](https://github.com/microsoft/vscode-react-native/pull/2128)
- Add telemetry toggle in vscode settings [#2131](https://github.com/microsoft/vscode-react-native/pull/2131)
- Add command to reopen QR code in webview for expo application [#2137](https://github.com/microsoft/vscode-react-native/pull/2137)
- Change path for findXcodeProject for iOS since RN 0.74.0 [#2140](https://github.com/microsoft/vscode-react-native/pull/2140)
- Change react native output regular expression to match success pattern [#2141](https://github.com/microsoft/vscode-react-native/pull/2141)
- Add optional argument in settings.json to hide indicator [#2157](https://github.com/microsoft/vscode-react-native/pull/2157)
- Internal changes:
  - Bump follow-redirects from 1.15.5 to 1.15.6 [#2123](https://github.com/microsoft/vscode-react-native/pull/2123)
  - Bump webpack-dev-middleware from 5.3.3 to 5.3.4 [#2127](https://github.com/microsoft/vscode-react-native/pull/2127)
  - Bump minimatch from 3.0.4 to 3.1.2 [#2130](https://github.com/microsoft/vscode-react-native/pull/2130)
  - Bump tar from 4.4.18 to 6.2.1 [#2132](https://github.com/microsoft/vscode-react-native/pull/2132)
  - Add unit test for metro config verification [#2134](https://github.com/microsoft/vscode-react-native/pull/2134)
  - Resolve CodeQL analysis alert: reg only replace its first occurence [#2148](https://github.com/microsoft/vscode-react-native/pull/2148)
  - Resolve CodeQL analysis alert: cross-site scripting vulnerability [#2152](https://github.com/microsoft/vscode-react-native/pull/2152)
  - Migrate pipeline to 1ES pipeline template - master pipeline [#2162](https://github.com/microsoft/vscode-react-native/pull/2162)
  - Bump braces and gulp [#2163](https://github.com/microsoft/vscode-react-native/pull/2163)
  - Migrate pipeline to 1ES pipeline tempalte - nightly pipeline [#2165](https://github.com/microsoft/vscode-react-native/pull/2165)
  - Bump braces from 3.0.2 to 3.0.3 [#2166](https://github.com/microsoft/vscode-react-native/pull/2166)
  - Bump ws from 7.4.6 to 7.5.10 [#2167](https://github.com/microsoft/vscode-react-native/pull/2167)

## 1.13.0

- Support react-native and expo doctor in command palette [#2116](https://github.com/microsoft/vscode-react-native/pull/2116)
- Skip extra commas for getting workspace settings [#2113](https://github.com/microsoft/vscode-react-native/pull/2113)
- Support .cjs metro config file [#2103](https://github.com/microsoft/vscode-react-native/pull/2103)
- Remove all Experimental tags for Hermes debugging [#2094](https://github.com/microsoft/vscode-react-native/issues/2094)
- Support default breakpoints filters for exceptions [#2097](https://github.com/microsoft/vscode-react-native/pull/2097)
- Update package and software version for each doc [#2093](https://github.com/microsoft/vscode-react-native/pull/2093)
- Internal changes:
  - Fix security vulnerabilities
  - Bump ip from 1.1.5 to 1.1.9 [#2112](https://github.com/microsoft/vscode-react-native/pull/2112)
  - Bump JSON5 1.0.1 to 1.0.2, 2.x.x to 2.2.2 [#2106](https://github.com/microsoft/vscode-react-native/pull/2106)
  - Bump follow-redirects from 1.15.2 to 1.15.4 [#2095](https://github.com/microsoft/vscode-react-native/pull/2095)
  - Verify node version when start RN packager [#2099](https://github.com/microsoft/vscode-react-native/pull/2099)
  - Improve metro config verification logic [#2100](https://github.com/microsoft/vscode-react-native/pull/2100)

## 1.12.3

- Handle settings file for unsaved workspace [#2077](https://github.com/microsoft/vscode-react-native/pull/2077)
- Documentation: debugging in vscode workspace [#2075](https://github.com/microsoft/vscode-react-native/pull/2075)
- Add command for launching Expo web application [#2073](https://github.com/microsoft/vscode-react-native/pull/2073)
- Handle comment line in workspace settings file [#2071](https://github.com/microsoft/vscode-react-native/pull/2071)
- Add command to download ExpoGo and install in simulator [#2064](https://github.com/microsoft/vscode-react-native/pull/2064)
- Internal changes:
  - Bump @babel/traverse from 7.14.2 to 7.23.2 [#2059](https://github.com/microsoft/vscode-react-native/pull/2059)
  - Fix gulp script failure on node18 [#2079](https://github.com/microsoft/vscode-react-native/pull/2079)
  - Bump vscode-test to 2.3.8 [#2083](https://github.com/microsoft/vscode-react-native/pull/2083)
  - Add unit test for workspace settings file with comment line [#2081](https://github.com/microsoft/vscode-react-native/pull/2081)
  - Bump eslint package to support typescript new version [#2088](https://github.com/microsoft/vscode-react-native/pull/2088)

## 1.12.2

- Fix react-native application crashing issue related to cdp event [#2055](https://github.com/microsoft/vscode-react-native/pull/2055)
- Add workspace setting to ignore specific project folder in multi-root workspace [#2061](https://github.com/microsoft/vscode-react-native/pull/2061)
- Internal changes:
  - Bump postcss from 8.4.26 to 8.4.31 in /test/smoke/package [#2053](https://github.com/microsoft/vscode-react-native/pull/2053)
  - Update vscode-debugadapter to @vscode/debugadapter [#2057](https://github.com/microsoft/vscode-react-native/pull/2057)
  - Bump @babel/traverse from 7.22.8 to 7.23.2 in /test/smoke/package [#2060](https://github.com/microsoft/vscode-react-native/pull/2060)
  - Add unit test for getting workspace settings [#2062](https://github.com/microsoft/vscode-react-native/pull/2062)

## 1.12.1

- Ignore merto config verification for expo application [#2040](https://github.com/microsoft/vscode-react-native/pull/2040)
- Add documentation for Android applicationIdSuffix customization and fix format [#2044](https://github.com/microsoft/vscode-react-native/pull/2044)
- Fix app launcher create issue in subfolder project [#2048](https://github.com/microsoft/vscode-react-native/pull/2048)
- Internal changes:
  - Resolve CodeQL analysis alert: Do not use eval or the Function constructor [#2034](https://github.com/microsoft/vscode-react-native/pull/2034)
  - Add unit test for CLI generation [#2036](https://github.com/microsoft/vscode-react-native/pull/2036)

## 1.12.0

- Support Expo web debugging [#1997](https://github.com/microsoft/vscode-react-native/pull/1997)
- Add Expo web debugging documentation [#2019](https://github.com/microsoft/vscode-react-native/pull/2019)
- Add metro bundler field in app.json for expo web debugging [#2021](https://github.com/microsoft/vscode-react-native/pull/2021)
- Verify metro.config.js when start debugging [#2023](https://github.com/microsoft/vscode-react-native/pull/2023)
- Internal changes:
  - Fix security vulnerabilities [#2015](https://github.com/microsoft/vscode-react-native/pull/2015)
  - Disable mocha spec reporter for unit test [#2017](https://github.com/microsoft/vscode-react-native/pull/2017)
  - Add unit test for expo web metro bundler setup [#2025](https://github.com/microsoft/vscode-react-native/pull/2025)

## 1.11.2

- Fix attach request for different metro ports [#2007](https://github.com/microsoft/vscode-react-native/pull/2007)
- Fix unexpected internal error [#2005](https://github.com/microsoft/vscode-react-native/pull/2005)
- Fix getting android sdk path logic in local.properties file [#1991](https://github.com/microsoft/vscode-react-native/pull/1991)
- Replace RN CLI by Expo CLI to start Metro in Expo debugging [#1987](https://github.com/microsoft/vscode-react-native/pull/1987)
- Fix show qrcode in output window function [#1985](https://github.com/microsoft/vscode-react-native/pull/1985)
- Internal changes:
  - Fix security vulnerabilities [#1994](https://github.com/microsoft/vscode-react-native/pull/1994)

## 1.11.1

- Support Expo EAS command: open the project page in a web browser [#1959](https://github.com/microsoft/vscode-react-native/pull/1959)
- Update vscode marketpace badge service [#1967](https://github.com/microsoft/vscode-react-native/pull/1967)
- Add command to quickly revert open module update [#1961](https://github.com/microsoft/vscode-react-native/pull/1961)
- Add argument to collect js-debug native verbose log [#1971](https://github.com/microsoft/vscode-react-native/pull/1971)
- Integrate react-native upgrade-helper [#1973](https://github.com/microsoft/vscode-react-native/pull/1973)
- Update documentation: debug out of project directory [#1980](https://github.com/microsoft/vscode-react-native/pull/1980)
- Internal changes:
  - Fix security vulnerabilities
  - Adding Microsoft SECURITY.MD [#1963](https://github.com/microsoft/vscode-react-native/pull/1963)
  - Check updates for all package modules in extension [#1951](https://github.com/microsoft/vscode-react-native/pull/1951)
  - Update typescript version to 5.0.4 and update related settings [#1956](https://github.com/microsoft/vscode-react-native/pull/1956)

## 1.11.0

- Support Hermes debugging for Expo SDK 48 [#1921](https://github.com/microsoft/vscode-react-native/pull/1921)
- Update documentation for Expo SDK 48 [#1929](https://github.com/microsoft/vscode-react-native/pull/1929)
- Remove 'Experimental' tag for iOS& Android Hermes debugger [#1935](https://github.com/microsoft/vscode-react-native/pull/1935)
- Add Hermes Expo debugger in debug-alt menu [#1942](https://github.com/microsoft/vscode-react-native/pull/1942)
- Add support for EAS build setup command [#1947](https://github.com/microsoft/vscode-react-native/pull/1947)
- Internal changes:
  - Update pipeline tasks - Component Detection& NOTICE File Generator [#1925](https://github.com/microsoft/vscode-react-native/pull/1925)
  - Run locale testing on vscode latest stable version [#1938](https://github.com/microsoft/vscode-react-native/pull/1938)
  - Cleanup and update 3rd party notices file [#1939](https://github.com/microsoft/vscode-react-native/pull/1939)

## 1.10.2

- Improve android sdk and adb.exe path reading logic [#1877](https://github.com/microsoft/vscode-react-native/pull/1877)
- Update vscode marketplace badge [#1893](https://github.com/microsoft/vscode-react-native/pull/1893)
- Add notification for local file changes [#1896](https://github.com/microsoft/vscode-react-native/pull/1896)
- Fix deprecated new Buffer() to Buffer.from [#1905](https://github.com/microsoft/vscode-react-native/pull/1905)
- Internal changes:
  - Add unit test for getting adb path logic [#1889](https://github.com/microsoft/vscode-react-native/pull/1889)
  - Update VSCE module from vsce to @vscode/vsce [#1897](https://github.com/microsoft/vscode-react-native/pull/1897)
  - Update module vscode-test to @vscode/test-electron, fix node ECONNRESET error in MacOS [#1908](https://github.com/microsoft/vscode-react-native/pull/1908)

## 1.10.1

- Improve expo package.json file checking logic for some previous expo versions [#1870](https://github.com/microsoft/vscode-react-native/issues/1870)
- Improve expo debugging output log user experience [#1874](https://github.com/microsoft/vscode-react-native/issues/1874)
- Fix bug: i.Parse() is not a function when add target:"simulator" in launch.json [#1856](https://github.com/microsoft/vscode-react-native/issues/1856)
- Avoid extension overwrite app.json in expo application [#1849](https://github.com/microsoft/vscode-react-native/pull/1849)
- Temporarily disable some parts of log hightlight for tm-grammar refactor [#1872](https://github.com/microsoft/vscode-react-native/pull/1872)
- Internal changes:
  - Fix Json5 version issue in package dependencies [#1851](https://github.com/microsoft/vscode-react-native/pull/1851)
  - Remove unused file from webpack [#1860](https://github.com/microsoft/vscode-react-native/pull/1860)
  - Enable CodeQL for ADO pipeline [#1863](https://github.com/microsoft/vscode-react-native/pull/1863)
  - Fix CodeQL issue: Disabling certificate validation is strongly discouraged [#1864](https://github.com/microsoft/vscode-react-native/issues/1864)
  - Fix CodeQL issue: This replaces only the first occurrence of "../" [#1865](https://github.com/microsoft/vscode-react-native/issues/1865)

## 1.10.0

- Update documentation for Hermes and Expo Hermes [#1827](https://github.com/microsoft/vscode-react-native/commit/9498893a1eb44e5d4af51251d25afe3d7be1295a)
- Improve react-native packager output log and error message [#1811](https://github.com/microsoft/vscode-react-native/commit/4b9b406bce36747a151614c6537573a8e66e50aa)
- Fix iOS debugger findXcodeProject function location [#1784](https://github.com/microsoft/vscode-react-native/commit/8f9463c248692a78f1bb8e19007977776064d6c1)
- Add Expo QR code to output window [#1786](https://github.com/microsoft/vscode-react-native/commit/b29085d1bbdd5ebf7d54348f54d94c4af4a42a9d)
- Improve json file reading logic [#1422](https://github.com/microsoft/vscode-react-native/pull/1422)
- Improve logging experience and add log color customize config [#1385](https://github.com/microsoft/vscode-react-native/pull/1385)
- Internal changes:
  - Switch husky hook from pre-push to pre-commit [#1841](https://github.com/microsoft/vscode-react-native/pull/1841)
  - Simplify and group existing task in gulpfile.js [#1828](https://github.com/microsoft/vscode-react-native/pull/1828)
  - Replace tasks in gulpfile.js with exports [#1815](https://github.com/microsoft/vscode-react-native/pull/1815)
  - Unit test and localization test improvement [#1821](https://github.com/microsoft/vscode-react-native/pull/1821)
  - Improve mocha test report [#1790](https://github.com/microsoft/vscode-react-native/pull/1790)

## 1.9.3

- Refactored RN commands. Implemented command cancelation. [#1744](https://github.com/microsoft/vscode-react-native/commit/36a2164531c4813b93ae053b80dbaf3413b5e047)
- Updated android environment check. [#1772](https://github.com/microsoft/vscode-react-native/commit/8609d70137598f25e88fb8b6413a7aae76645c65)
- Implemented checks for environment of Rect Native macOS projects. [#1763](https://github.com/microsoft/vscode-react-native/commit/60d514743b175cebe4ff6891f964b5944da92e39)
- Improved extension security [#1757](https://github.com/microsoft/vscode-react-native/commit/a96ac6ce08c9ab607efaa9518a298d3b2a7a7467), [#1761](https://github.com/microsoft/vscode-react-native/commit/8517b16071d0d04a80b11a17ab8d6254fca3389e), [#1760](https://github.com/microsoft/vscode-react-native/commit/fc7319c75ba5f8933a1ccb95eb36179bc601ccfa), [#1759](https://github.com/microsoft/vscode-react-native/commit/a690c6bc153f3a5a2c50fda0a387b26c50dd52a7)

## 1.9.2

- Fixed debug session restarting [#1745](https://github.com/microsoft/vscode-react-native/pull/1745)
- Improved debug session termination handling for Direct debugging [#1747](https://github.com/microsoft/vscode-react-native/pull/1747)
- Improved the pattern for successful iOS build to support the `run-ios` command without verbose logs [#1755](https://github.com/microsoft/vscode-react-native/pull/1755)
- Updated outdated documentation [#1748](https://github.com/microsoft/vscode-react-native/pull/1748)

## 1.9.1

- Fixed debugging issues caused by incorrect sourcemap URL detection if some additional packages were installed, such as `react-native-cn-quill` [#1730](https://github.com/microsoft/vscode-react-native/pull/1730)
- Fixed extension's debugger behavior in case another debugger has connected to React Native iOS Hermes application [#1729](https://github.com/microsoft/vscode-react-native/pull/1729)
- Implemented support for projects with React Native canary builds, thanks to [Andrew Coates(@acoates-ms)](https://github.com/acoates-ms) [#1734](https://github.com/microsoft/vscode-react-native/pull/1734), [#1736](https://github.com/microsoft/vscode-react-native/pull/1736)
- Implemented user's development environment checking for common problems for React Native Windows projects [#1733](https://github.com/microsoft/vscode-react-native/pull/1733)
- Improved extension security [#1739](https://github.com/microsoft/vscode-react-native/pull/1739)

## 1.9.0

- Added the `Check development environment configuration` Command Palette command intended for checking user's React Native development environment for common problems [#1702](https://github.com/microsoft/vscode-react-native/pull/1702)
- Added `env` and `envFile` paramenters to attach debugging configurations [#1707](https://github.com/microsoft/vscode-react-native/pull/1707)
- Contributed React Native Tools getting started guide to the [`Get Started` page](https://code.visualstudio.com/updates/v1_57#_new-getting-started-experience) of VS Code [#1698](https://github.com/microsoft/vscode-react-native/pull/1698)
- Enhanced documentation about the Network inspector and Element inspector [#1716](https://github.com/microsoft/vscode-react-native/pull/1716), [#1698](https://github.com/microsoft/vscode-react-native/pull/1698)
- Improved extension security [#1723](https://github.com/microsoft/vscode-react-native/pull/1723), [#1726](https://github.com/microsoft/vscode-react-native/pull/1726)
- Internal changes:
  - Unit tests improvements [#1706](https://github.com/microsoft/vscode-react-native/pull/1706), [#1711](https://github.com/microsoft/vscode-react-native/pull/1711), [#1709](https://github.com/microsoft/vscode-react-native/pull/1709)
  - Enhanced ESLint rules and code style [#1708](https://github.com/microsoft/vscode-react-native/pull/1708)
  - Moved master build and extension packaging to Linux [#1722](https://github.com/microsoft/vscode-react-native/pull/1722)

## 1.8.1

- Fixed debugging on reloading React Native Hermes applications [#1696](https://github.com/microsoft/vscode-react-native/pull/1696)
- Optimized device and emulator targets selection [#1699](https://github.com/microsoft/vscode-react-native/pull/1699)
- Added user survey notifications [#1701](https://github.com/microsoft/vscode-react-native/pull/1701)

## 1.8.0

- Improved device and emulator targets selection [#1673](https://github.com/microsoft/vscode-react-native/pull/1673)
- Implemented support of [debugging without creating a "launch.json" file](https://github.com/microsoft/vscode-react-native#debugging-react-native-applications). Now it's possible to start debugging via dynamic debug configurations or the Debug button in the Editor Title area menu [#1687](https://github.com/microsoft/vscode-react-native/pull/1687)
- Adapted the extension for debugging Expo SDK 43 applications [#1691](https://github.com/microsoft/vscode-react-native/pull/1691)
- Internal changes:
  - Smoke tests were updated to work with iOS 15.0 and Expo SDK 43 [#1690](https://github.com/microsoft/vscode-react-native/pull/1690), [#1691](https://github.com/microsoft/vscode-react-native/pull/1691)
  - Bumped Node.js version in unit tests to 14 [#1695](https://github.com/microsoft/vscode-react-native/pull/1695)

## 1.7.1

- Improved behavior of Packager status indicator [#1680](https://github.com/microsoft/vscode-react-native/pull/1680)
- Fixed debugging performance issue [#1684](https://github.com/microsoft/vscode-react-native/pull/1684)
- Improved extension security [#1682](https://github.com/microsoft/vscode-react-native/pull/1682)
- Internal changes:
  - Smoke tests were updated to work with VS Code 1.61.0 [#1682](https://github.com/microsoft/vscode-react-native/pull/1682)

## 1.7.0

- Fixed forwarding security certificates for Network inspector on Windows [#1661](https://github.com/microsoft/vscode-react-native/pull/1661)
- Improved Expo dependencies management: moved [configuration](https://github.com/microsoft/vscode-react-native#configure-dependencies-versions-for-debugging-expo-projects) of all packages versions to the `react-native.expo.dependencies` parameter [#1665](https://github.com/microsoft/vscode-react-native/pull/1665)
- Bumped versions of Expo dependencies to the most recent ones [#1676](https://github.com/microsoft/vscode-react-native/pull/1676)
- Improved extension security [#1658](https://github.com/microsoft/vscode-react-native/pull/1658), [#1670](https://github.com/microsoft/vscode-react-native/pull/1670)
- Internal changes:
  - Migrated to async/await API [#1637](https://github.com/microsoft/vscode-react-native/pull/1637)
  - Updated WebdriverIO version in smoke tests to the latest [#1662](https://github.com/microsoft/vscode-react-native/pull/1662)

## 1.6.1

- Improved error logging on debugging [#1633](https://github.com/microsoft/vscode-react-native/pull/1633)
- Improved parsing of `sdk.dir` parameter in Android `local.properties` [#1643](https://github.com/microsoft/vscode-react-native/pull/1643)
- Fixed typos in error messages, thanks to [Alexander Sklar(@asklar)](https://github.com/asklar) [#1648](https://github.com/microsoft/vscode-react-native/pull/1648)
- Enhanced documentation about extension commands usage [#1649](https://github.com/microsoft/vscode-react-native/pull/1649)
- Improved tips notifications functionality [#1642](https://github.com/microsoft/vscode-react-native/pull/1642)
- Added a settings parameter for controlling the version of the `@expo/ngrok` package [#1652](https://github.com/microsoft/vscode-react-native/pull/1652)
- Improved extension security [#1635](https://github.com/microsoft/vscode-react-native/pull/1635), [#1640](https://github.com/microsoft/vscode-react-native/pull/1640), [#1641](https://github.com/microsoft/vscode-react-native/pull/1641)

## 1.6.0

- Added support of debugging of React Native for Windows Hermes applications: [more info](https://github.com/microsoft/vscode-react-native#windows-hermes-debugging) [#1624](https://github.com/microsoft/vscode-react-native/pull/1624)
- Added tips about rarely used extension features [#1610](https://github.com/microsoft/vscode-react-native/pull/1610)
- Updated documentation about `ios-deploy` installation, thanks to [Lucas Johnston(@lucasjohnston)](https://github.com/lucasjohnston) [#1611](https://github.com/microsoft/vscode-react-native/pull/1611)
- Implemented debugging of Expo Hermes applications [#1608](https://github.com/microsoft/vscode-react-native/pull/1608)
- Added context variables to configure custom key bindings with [`when` clauses](https://code.visualstudio.com/docs/getstarted/keybindings#_when-clause-contexts) for pair extension commands [#1606](https://github.com/microsoft/vscode-react-native/pull/1606)
- Improved extension security [#1625](https://github.com/microsoft/vscode-react-native/pull/1625)
- Internal changes:
  - Smoke tests were updated to work with VS Code 1.58.1 [#1609](https://github.com/microsoft/vscode-react-native/pull/1609)

## 1.5.2

- Added the `sourceMapRenames` parameter to debugging configurations [#1602](https://github.com/microsoft/vscode-react-native/pull/1602)
- Implemented debugging mode control for macOS apps [#1589](https://github.com/microsoft/vscode-react-native/pull/1589)
- Added the `sourceMapPathOverrides` parameter to launch debugging configurations [#1589](https://github.com/microsoft/vscode-react-native/pull/1589)
- Implemented settings parameters for controlling versions of the `xdl` and `@expo/metro-config` packages [#1578](https://github.com/microsoft/vscode-react-native/pull/1578)
- Added `Run Windows` and `Run MacOS` Command Palette commands for running RNW and RNmacOS apps [#1576](https://github.com/microsoft/vscode-react-native/pull/1576)
- Improved extension security [#1587](https://github.com/microsoft/vscode-react-native/pull/1587), [#1592](https://github.com/microsoft/vscode-react-native/pull/1592), [#1593](https://github.com/microsoft/vscode-react-native/pull/1593), [#1594](https://github.com/microsoft/vscode-react-native/pull/1594)
- Internal changes:
  - Adapted new VS Code API version for creating Packager status indicator on the status bar [#1597](https://github.com/microsoft/vscode-react-native/pull/1597)

## 1.5.1

- Improved debugging on remote Android devices [#1577](https://github.com/microsoft/vscode-react-native/pull/1577)
- Fixed getting React Native version in cases `projectRoot` has been customized [#1583](https://github.com/microsoft/vscode-react-native/pull/1583)
- Improved extension security [#1581](https://github.com/microsoft/vscode-react-native/pull/1581), [#1579](https://github.com/microsoft/vscode-react-native/pull/1579)

## 1.5.0

- Removed support of the deprecated WPF platform [#1554](https://github.com/microsoft/vscode-react-native/pull/1554)
- Improved Expo tunnel debugging and set default Expo host type as `lan` [#1556](https://github.com/microsoft/vscode-react-native/pull/1556)
- Added support of the `--appIdSuffix` flag to `runArguments` for Android apps [#1549](https://github.com/microsoft/vscode-react-native/pull/1549)
- Implemented Network Inspector [#1550](https://github.com/microsoft/vscode-react-native/pull/1550)
- Improved multiroot workspace support [#1540](https://github.com/microsoft/vscode-react-native/pull/1540)
- Improved error handling for building React Native for Windows apps [#1560](https://github.com/microsoft/vscode-react-native/pull/1560)
- Improved extension security [#1565](https://github.com/microsoft/vscode-react-native/pull/1565)
- Implemented support of [Workspace Trust feature](https://github.com/microsoft/vscode-react-native/issues/1559) [#1563](https://github.com/microsoft/vscode-react-native/pull/1563)
- Configured support of [virtual workspaces](https://github.com/microsoft/vscode-react-native/issues/1562) [#1570](https://github.com/microsoft/vscode-react-native/pull/1570)
- Internal changes:
  - Updated code coverage checking functional [#1570](https://github.com/microsoft/vscode-react-native/pull/1570)
  - Stabilized Expo smoke tests [#1568](https://github.com/microsoft/vscode-react-native/pull/1568)

## 1.4.2

- Added support for debugging AppleTV apps, thanks to [Michele Bonazza(@micheleb)](https://github.com/micheleb) [#1498](https://github.com/microsoft/vscode-react-native/pull/1498)
- Improved extension security [#1538](https://github.com/microsoft/vscode-react-native/pull/1538), [#1527](https://github.com/microsoft/vscode-react-native/pull/1527), [#1547](https://github.com/microsoft/vscode-react-native/pull/1547)
- Resolved a conflict with [vscode-jest](https://github.com/jest-community/vscode-jest) extension while fast refreshing React Native apps [#1530](https://github.com/microsoft/vscode-react-native/pull/1530)
- Migrated from `@expo/xdl` package to `xdl` package for debugging Expo applications [#1532](https://github.com/microsoft/vscode-react-native/pull/1532)
- Internal changes:
  - Improved sending error events to Telemetry [#1526](https://github.com/microsoft/vscode-react-native/pull/1526)

## 1.4.1

- Fixed resolving of custom file extensions while starting the packager for Expo [#1502](https://github.com/microsoft/vscode-react-native/pull/1502)
- Updated documentation for debugging RNW apps [#1513](https://github.com/microsoft/vscode-react-native/pull/1513)
- Enhanced extension security [#1521](https://github.com/microsoft/vscode-react-native/pull/1521), [#1505](https://github.com/microsoft/vscode-react-native/pull/1505), [#1520](https://github.com/microsoft/vscode-react-native/pull/1520)
- Internal changes:
  - Smoke tests refactoring [#1507](https://github.com/microsoft/vscode-react-native/pull/1507)

## 1.4.0

- Added support of debugging of React Native macOS Hermes applications: [more info](https://github.com/microsoft/vscode-react-native#macos-hermes-debugging) [#1495](https://github.com/microsoft/vscode-react-native/pull/1495)
- Added support of debugging of React Native iOS Hermes applications: [more info](https://github.com/microsoft/vscode-react-native#ios-hermes-debugging) [#1488](https://github.com/microsoft/vscode-react-native/pull/1488)
- Fixed attachment to the packager after a previous failed attempt to attach to it [#1489](https://github.com/microsoft/vscode-react-native/pull/1489)

## 1.3.0

- Enhanced creation of debugging configurations. Now debugging configurations are generated interactively. You just need to click on `React Native` button in the IntelliSense prompt in `launch.json` file and then select required parameters in selection panels [#1468](https://github.com/microsoft/vscode-react-native/pull/1468)
- Added a notification with a link to the CHANGELOG after the extension update [#1476](https://github.com/microsoft/vscode-react-native/pull/1476)
- Fixed the bug with incorrect recursive deletion of paths when activating the extension [#1481](https://github.com/microsoft/vscode-react-native/pull/1481)
- Improved extension security [#1472](https://github.com/microsoft/vscode-react-native/pull/1472)
- Enhanced contributing guide and documentation about debugging React Native for Windows and macOS applications [#1477](https://github.com/microsoft/vscode-react-native/pull/1477), [#1469](https://github.com/microsoft/vscode-react-native/pull/1469)
- Internal changes:
  - Fixed ESLint issues in the code and added Prettier support [#1463](https://github.com/microsoft/vscode-react-native/pull/1463), [#1475](https://github.com/microsoft/vscode-react-native/pull/1475)

## 1.2.0

- Added `Run React Native LogCat Monitor` and `Stop React Native LogCat Monitor` Command Palette commands. These commands allow to control LogCat outputs monitoring and create monitors for Android devices on demand. See [more information here](https://github.com/microsoft/vscode-react-native#configure-an-android-logcat-monitor) [#1461](https://github.com/microsoft/vscode-react-native/pull/1461)
- Updated documentation for cases when React Native projects are opened via symbolic links on Linux. This might cause sourcemaps breakage, so it is not recommended [#1459](https://github.com/microsoft/vscode-react-native/pull/1459)
- Internal changes:
  - Smoke tests improvements [#1441](https://github.com/microsoft/vscode-react-native/issues/1441)

## 1.1.1

- Updated the extension supported languages for breakpoints in order to work with the latest VS Code API [#1451](https://github.com/microsoft/vscode-react-native/pull/1451)

## 1.1.0

- Added React Native macOS debugging support: [more info](https://github.com/microsoft/vscode-react-native#react-native-for-macos) [#1409](https://github.com/microsoft/vscode-react-native/pull/1409)
- Added support for `openExpoQR` debugging argument determining whether to open a tab with a QR code after launching the Expo server or not. Enhanced the workflow for Expo server starting [#1413](https://github.com/microsoft/vscode-react-native/pull/1413)
- Fixed launch scenarios for iOS direct debugging [#1430](https://github.com/microsoft/vscode-react-native/pull/1430)
- Values in the `target` debug scenario argument are no longer replaced by UDID in case the existing simulator name is already used there [#1431](https://github.com/microsoft/vscode-react-native/pull/1431)
- Fixed minor extension issues [#1424](https://github.com/microsoft/vscode-react-native/issues/1424), [#1425](https://github.com/microsoft/vscode-react-native/issues/1425)

## 1.0.1

- Fixed issue connected to incorrect project caching when the `projectRoot` argument is used in `settings.json`

## 1.0.0

- Added `sourcemaps` parameters for Direct debugging scenarios [#1395](https://github.com/microsoft/vscode-react-native/pull/1395)
- Fixed the `Debug Windows` scenario for React Native Windows applications v0.63 [#1395](https://github.com/microsoft/vscode-react-native/pull/1395), [#1412](https://github.com/microsoft/vscode-react-native/pull/1412)
- Implemented experimental support of iOS direct debugging. It could be used in next versions of React Native with support of [TurboModules](https://github.com/react-native-community/discussions-and-proposals/issues/40) and [Hermes engine for iOS](https://github.com/facebook/hermes/issues/34) [#1367](https://github.com/microsoft/vscode-react-native/pull/1367)
- Implemented selection of iOS and Android emulators for launch and run scenarios and Command Palette commands [#1361](https://github.com/microsoft/vscode-react-native/pull/1361), [#1374](https://github.com/microsoft/vscode-react-native/pull/1374)
- Implemented automatic launch of the packager in `attach` scenarios in case it is not running yet [#1320](https://github.com/microsoft/vscode-react-native/pull/1320)
- Added scenarios (`Run Android, Run iOS, etc`) to run applications without debugging [#1319](https://github.com/microsoft/vscode-react-native/pull/1319)
- Minor logging improvement [#1392](https://github.com/microsoft/vscode-react-native/pull/1392), [#1330](https://github.com/microsoft/vscode-react-native/pull/1330)
- Updated documentation
- The minimum supported version of VS Code has been increased from `1.31.0` to `1.40.0`
- Internal changes:
  - Migrated from the [`vscode-node-debug2`](https://github.com/microsoft/vscode-node-debug2) debugger to [`js-debug`](https://github.com/microsoft/vscode-js-debug) one
  - Integrated the debug adapter directly inside the extension, which allows VS Code to connect to it instead of launching a new external debug adapter per extension's debugging session. See [`DebugAdapterDescriptorFactory`](https://code.visualstudio.com/api/extension-guides/debugger-extension#alternative-approach-to-develop-a-debugger-extension) approach for more details
  - Improved debug sessions control
  - Added Webpack bundling for the extension [#1308](https://github.com/microsoft/vscode-react-native/pull/1308)
  - Got rid of Q promises [#1354](https://github.com/microsoft/vscode-react-native/pull/1354)

## 0.17.0

- Enhanced extension security [#1339](https://github.com/microsoft/vscode-react-native/pull/1339), [#1350](https://github.com/microsoft/vscode-react-native/pull/1350), [#1355](https://github.com/microsoft/vscode-react-native/pull/1355), [#1362](https://github.com/microsoft/vscode-react-native/pull/1362)
- Updated extension troubleshooting for the Expo debugging case [#1338](https://github.com/microsoft/vscode-react-native/pull/1338)
- Fixed the Github organisation name capitalization in URLs to the repository, thanks to [Frieder Bluemle(@friederbluemle)](https://github.com/friederbluemle) [#1324](https://github.com/microsoft/vscode-react-native/pull/1324)
- Updated Packager statusbar indicator representation [#1340](https://github.com/microsoft/vscode-react-native/pull/1340), [#1353](https://github.com/microsoft/vscode-react-native/pull/1353):
  - Now there are two representations available: `Full` and `Short`. To change it add `react-native.packager.status-indicator` property with a value `Full` for full representation or `Short` for icon only mode. [More info](https://github.com/microsoft/vscode-react-native/pull/1353).

## 0.16.1

- Improved extension security [#1310](https://github.com/microsoft/vscode-react-native/pull/1310), [#1329](https://github.com/microsoft/vscode-react-native/pull/1329)
- Fixed the incorrect handling of spaces in `adb` path from `local.properties` [#1326](https://github.com/microsoft/vscode-react-native/pull/1326)
- Internal changes:
  - Migrated from TSLint to ESLint [#1315](https://github.com/microsoft/vscode-react-native/pull/1315)
  - Implemented service for running different checks of the extension work [#1309](https://github.com/microsoft/vscode-react-native/pull/1309), [#1322](https://github.com/microsoft/vscode-react-native/pull/1322)
  - Smoke tests were updated to work with VS Code 1.45.1 and Expo SDK 38

## 0.16.0

- Improved extension security [#1253](https://github.com/microsoft/vscode-react-native/pull/1253)
- Updated extension license to MIT [#1286](https://github.com/microsoft/vscode-react-native/pull/1286)
- Fixed fonts usage with Expo SDK 37 [#1260](https://github.com/microsoft/vscode-react-native/pull/1260), [#1264](https://github.com/microsoft/vscode-react-native/pull/1264)
- Increased packager starting time and fixed handling of StatusBar items click [#1268](https://github.com/microsoft/vscode-react-native/pull/1268)
- Fixed links in Table of Contents and typos, thanks to [Max von Webel(@343max)](https://github.com/343max) [#1284](https://github.com/microsoft/vscode-react-native/pull/1284)
- Internal changes:
  - Migrated unit tests to vscode-test [#1256](https://github.com/microsoft/vscode-react-native/pull/1256)
  - Updated smoke tests docs [#1281](https://github.com/microsoft/vscode-react-native/pull/1281)

## 0.15.0

- Improved extension security [#1227](https://github.com/microsoft/vscode-react-native/pull/1227)
- Added an option to add environment variables to the React Native packager process. [More info](https://github.com/microsoft/vscode-react-native#custom-environment-variables) [#1248](https://github.com/microsoft/vscode-react-native/pull/1248)
- Readme extension homepage has been updated [#1243](https://github.com/microsoft/vscode-react-native/pull/1243), [#1250](https://github.com/microsoft/vscode-react-native/pull/1250), [#1251](https://github.com/microsoft/vscode-react-native/pull/1251)
- Minor logging improvement [#1237](https://github.com/microsoft/vscode-react-native/pull/1237)
- Internal changes:
  - Added YAML Azure Pipelines support for the extension repository
  - Smoke tests were updated to work with React Native 0.62 and Expo SDK 37

## 0.14.2

- Improved extension security [#1219](https://github.com/microsoft/vscode-react-native/pull/1219), [#1222](https://github.com/microsoft/vscode-react-native/pull/1222), [#1223](https://github.com/microsoft/vscode-react-native/pull/1223), [#1224](https://github.com/microsoft/vscode-react-native/pull/1224)
- Updated extension dependencies [#1224](https://github.com/microsoft/vscode-react-native/pull/1224)
- Added support for running iOS debugging on a specific device using flag `target: 'device=<iOS_device_name>'`. [More info](https://github.com/microsoft/vscode-react-native/blob/master/doc/debugging.md#debugging-on-ios-device). [#1207](https://github.com/microsoft/vscode-react-native/pull/1207)
- Fixed launch of iOS apps with custom project's configuration: custom scheme name, custom app bundle name. [#1213](https://github.com/microsoft/vscode-react-native/pull/1213)

## 0.14.1

- Implemented Expo debugging without mandatory logging in and Internet connection [#1188](https://github.com/microsoft/vscode-react-native/issues/1188)
  - Added `expoHostType` parameter to Expo debug scenario configuration. See the [documentation](https://github.com/microsoft/vscode-react-native#react-native-debug-configuration-properties) for more details
- Fixed iOS debugging according to [XCode build caching changes in React Native CLI v3.1.0](https://github.com/react-native-community/cli/releases/tag/v3.1.0) [#1198](https://github.com/microsoft/vscode-react-native/issues/1198)

## 0.14.0

- Enhanced extension security [#1171](https://github.com/microsoft/vscode-react-native/pull/1171)
- Deps: `vscode-chrome-debug-core@6.8.8` [#1193](https://github.com/microsoft/vscode-react-native/pull/1193)
- Enhanced extension logging [#1175](https://github.com/microsoft/vscode-react-native/pull/1175)
- Added `Debug Windows` scenario configuration to extension's debug scenarios configurations layouts ([#1189](https://github.com/microsoft/vscode-react-native/pull/1189), [#1191](https://github.com/microsoft/vscode-react-native/pull/1191)), thanks to [David Serafimov(@nasadigital)](https://github.com/nasadigital)
- Fixed typos in documentation ([#1190](https://github.com/microsoft/vscode-react-native/pull/1190)), thanks to [Ivan Tse(@ivantse)](https://github.com/ivantse)
- Enhanced React Native Hermes applications debugging [#1099](https://github.com/microsoft/vscode-react-native/issues/1099) ([#548](https://github.com/microsoft/vscode-chrome-debug-core/pull/548))
  - Fixed incorrect displaying of `Global`, `Closure` variables
  - Fixed incorrect displaying of value of numeric variables
  - Fixed incorrect displaying of `this` object content
  - Fixed incorrect handling of arrays on debugging
  - Fixed displaying of redundant React Native Hermes native functions calls in Call Stack [#1187](https://github.com/microsoft/vscode-react-native/pull/1187)
- Internal changes:
  - Enhanced smoke tests workflow ([#1180](https://github.com/microsoft/vscode-react-native/pull/1180))
  - Enhanced extension telemetry ([#1175](https://github.com/microsoft/vscode-react-native/pull/1175))

## 0.13.2

- Added support for Haul packager 0.15 [#1166](https://github.com/microsoft/vscode-react-native/pull/1166)
- Fixed security vulnerability [#1165](https://github.com/microsoft/vscode-react-native/pull/1165)

## 0.13.1

- Fixed command palette commands execution in cases when `projectRoot` has been customized [#1160](https://github.com/microsoft/vscode-react-native/pull/1160)

## 0.13.0

- The algorithm of processing React Native CLI commands was changed, the [following changes were made](https://github.com/microsoft/vscode-react-native/pull/1093):
  - Extension can now work without the `react-native-cli` installed globally. Now it uses local CLI from `react-native` package installed in `node_modules` of the React Native project
  - Added `reactNativeGlobalCommandName` property support to `settings.json` that is allowing to switch between locally installed CLI and global ones ([more info](https://github.com/microsoft/vscode-react-native/blob/master/doc/customization.md#setting-up-react-native-global-cli))
  - Added error handling in cases if React Native package is not installed in `node_modules`
- Added additional verbose mode error logging in cases if `settings.json` file is incorrect or absent [#1148](https://github.com/microsoft/vscode-react-native/pull/1148)
- Fixed --project-path React Native command argument handling for iOS [#1143](https://github.com/microsoft/vscode-react-native/pull/1143)
- Fixed Hermes debug scenarios quick configurations names [#1140](https://github.com/microsoft/vscode-react-native/pull/1140)
- Fixed `port` argument handling for launch and attach Hermes debug scenarios [#1140](https://github.com/microsoft/vscode-react-native/pull/1140)
- Added support for `@expo/xdl` greater than 56.1 [#1155](https://github.com/microsoft/vscode-react-native/pull/1155), [@expo/expo-cli#864](https://github.com/expo/expo-cli/issues/864)
- Improved extension security [#1145](https://github.com/microsoft/vscode-react-native/pull/1145)

## 0.12.1

- Fixed debugging issues with React Native 0.61 applications if some additional packages were installed, such as `react-native-navigation` or `react-native-splash-screen`

## 0.12.0

- Added experimental support for React Native Android applications on Hermes engine. Experimental means that the debugger is on early stage of development and some bugs can be revealed. If you tried experimental feature and would like to provide feedback, please post it to [Github issue](https://github.com/microsoft/vscode-react-native/issues/1099).
- Added support for React Native 0.61 [#1122](https://github.com/microsoft/vscode-react-native/pull/1122)
- Added wait phase for initializing React Native app bundle sourcemaps to avoid breakpoints skip on application initialization [#1081](https://github.com/microsoft/vscode-react-native/issues/1081)
- Added [inline breakpoints feature](https://github.com/microsoft/vscode/issues/31612) support
- Improved extension security [#1125](https://github.com/microsoft/vscode-react-native/pull/1125)

## 0.11.2

- Fixed `Attach to packager` debugging issue when Haul packager is being used [#1108](https://github.com/microsoft/vscode-react-native/issues/1108)
- Optimized extension activation events [#1114](https://github.com/microsoft/vscode-react-native/pull/1114)

## 0.11.1

- Fixed debugging issue when using `broadcast-channels` package in React Native application [#1083](https://github.com/microsoft/vscode-react-native/issues/1083)
- Added `launchActivity` debug configuration parameter for Android allowing to choose the activity to launch on `Debug Android` scenario [#1084](https://github.com/microsoft/vscode-react-native/pull/1084)
- Added error handling for some specific cases [#1086](https://github.com/microsoft/vscode-react-native/pull/1086)
- Optimized extension activation events [#1103](https://github.com/microsoft/vscode-react-native/pull/1103)

## 0.11.0

- Fixed the folder `.vscode/.react` isn't created when opening directory with nested RN project
- Fixed usage of removed `-v` option for `react-native` command from @react-native-community/cli
- Updated extension translation
- [Internal] Improved smoke tests workflow

## 0.10.2

- Fixed security vulnerabilities ([#1050](https://github.com/microsoft/vscode-react-native/pull/1050), [#1052](https://github.com/microsoft/vscode-react-native/pull/1052), [#1055](https://github.com/microsoft/vscode-react-native/pull/1055))
- Fixed readme markup ([#1051](https://github.com/microsoft/vscode-react-native/pull/1051))

## 0.10.1

- Added support for React Native 0.60 ([#1043](https://github.com/microsoft/vscode-react-native/pull/1043))
- Fixed `diff` security vulnerability ([#1029](https://github.com/microsoft/vscode-react-native/pull/1029))
- `program` debug configuration property is deprecated and will be removed in future, please remove it from debug configurations and replace it by `"cwd": "${workspaceFolder}"`
- Added documentation for debug configurations properties ([#1040](https://github.com/microsoft/vscode-react-native/pull/1040))

## 0.10.0

- Added support for Expo SDK 33 ([#1025](https://github.com/microsoft/vscode-react-native/pull/1025))
- Simplified `launch.json` debug configuration file generation, added debug configuration provider UI which allows to choose needed debug configurations ([#830](https://github.com/microsoft/vscode-react-native/issues/830))
- `outDir` debug configuration property was removed, `sourceMaps` property was excluded from initial debug configurations and set to `true` if not specified explicitly ([#1033](https://github.com/microsoft/vscode-react-native/pull/1033))
- Changed `Reload App` Command Pallete command approach for Android ([#1016](https://github.com/microsoft/vscode-react-native/pull/1016)), thanks to [Alter Code(@muhamad-rizki)](https://github.com/muhamad-rizki)
- Fixed some logging typos ([#1018](https://github.com/microsoft/vscode-react-native/pull/1018)), thanks to [Adam Krantz(@akrantz)](https://github.com/akrantz)

## 0.9.3

- Fixed `Show Dev Menu` and `Reload App` Command Pallette commands for iOS ([#978](https://github.com/microsoft/vscode-react-native/issues/978))
- Fixed debugging functionality on Node.js 12 due to deprecating of Node cli argument `--debug-brk` ([#1000](https://github.com/microsoft/vscode-react-native/issues/1000))
- Fixed scheme configuration variable handling for iOS native apps, added instruction for using `scheme` variable ([#989](https://github.com/microsoft/vscode-react-native/issues/989))
- Added debug configuration setup instruction[(#986)](https://github.com/microsoft/vscode-react-native/pull/986), thanks to [Peadar Coyle(@springcoil)](https://github.com/springcoil)
- Changed extension publisher from `vsmobile` to `msjsdiag`

## 0.9.2

- Fixed issue when using `console.trace()` caused error on native app [#974](https://github.com/microsoft/vscode-react-native/issues/974)
- Fixed [tar security vulnerabilities](https://www.npmjs.com/advisories/803)
- Fixed logging for `attach` event
- Updated documentation

## 0.9.1

- Added debugger configuration parameter `debuggerWorkerUrlPath` that provides the ability to change path to the React Native `debuggerWorker.js` file [#947](https://github.com/microsoft/vscode-react-native/issues/947)
- Fixed [js-yaml security vulnerability](https://www.npmjs.com/advisories/788)
- Bumped debug core dependencies versions to the more recent ones
- Fixed wording for "Run Android on Emulator" command, thanks to [Frieder Bluemle(@friederbluemle)](https://github.com/friederbluemle)

## 0.9.0

- Finished localization of the extension
- Bumped debug core dependencies versions to the more recent ones
- Fixed debugging issue on iOS due to changes in building process in RN 0.59
- Fixed several documentation wordings, thanks to [Kristian Sakarisson (@Sakarisson)](https://github.com/Sakarisson), [Brendan McGill (@brendanmc6)](https://github.com/brendanmc6)
- Other minor improvements

## 0.8.0

- Improved extension security
- Improved error logging
- Improved Expo login workflow
- Added warning if RN application is being ran using `Debug In Exponent` configuration and `expo` package is not installed [#882](https://github.com/microsoft/vscode-react-native/issues/882)
- Fixed debugger url problem for haul projects [#875](https://github.com/microsoft/vscode-react-native/issues/875)
- Added localization for next languages:
  - Chinese Simplified
  - Chinese Traditional
  - Japanese
  - Korean
  - German
  - French
  - Spanish
  - Russian
  - Italian
  - Czech
  - Turkish
  - Portuguese
  - Polish

**Some localizations may not be completed, they will be updated in future**

## 0.7.0

- Added `Run Element Inspector` command that runs standalone [React Developer Tools](https://github.com/facebook/react-devtools)
- Migrate to [WebView Api](https://code.visualstudio.com/docs/extensions/webview) instead of using deprecated `vscode.previewHtml` command
- Added minimal externalization support for Italian language
- Moved to Azure pipelines builds instead of Travis CI for pull requests validation
- Replaced deprecated dependency gulp-util
- Updated documentation: improved `Debugging React Native applications` section and Expo instructions

## 0.6.18

- Fix parsing `sdk.dir` in `android/local.properties` on Windows machines

## 0.6.17

- Return changes from 0.6.14 - 0.6.15
- Added support for react-native versions >= 0.57
- Bug fixes

## 0.6.16

- Reverted to the state of 0.6.13

## 0.6.15

- Fixed critical issue with android debugging introduced in 0.6.14

## 0.6.14

- Added reading SDK location from `local.properties`
- Added support for building iOS apps with custom configuration names
- Bug fixes and improvements

## 0.6.13

- Fixed "Inverified breakpoint" error while debugging apps with RN >= 0.54.3 < 0.55
- Fixed issue with ignoring getAssetExts() in rn-cli.config.js during debugging
- Fixed leaking global variable "process.versions" from debugger process to worker

## 0.6.12

- Added debugger for WPF platform(react-native-windows > 0.55.0)
- Minor bug fixes and improvements

## 0.6.11

- Fixed activation event promises handling
- Fixed "connect ENOENT \*.sock" error during debugging from within non React Native project root
- Minor bug fixes and improvements

## 0.6.10

- Minor fixes and improvements

## 0.6.9

- Migrated CodePush functionality to App Center extension for VS Code

## 0.6.8

- Bug fixes

## 0.6.7

- Bug fixes

## 0.6.6

- Bug fixes

## 0.6.5

- Fixed issue with SourceMaps generation for RN 0.54.x

## 0.6.4

- Narrow down activation events for extension
- Remove local file dependencies for code-push libs from package.json
- Bug fixes

## 0.6.3

- Updated README

## 0.6.2

- Fixed issue with finding index{os}.js file

## 0.6.1

- Fixed issue with detecting react-native-code-push
- Minor fixes

## 0.6.0

- Added support for react-native-code-push commands

## 0.5.7

- Bug fixes

## 0.5.6

- Bug fixes

## 0.5.4

- Bug fixes

## 0.5.3

- Environment Variable setting for debug configurations
- Improved multi-root workspaces support
- Bug fixes

## 0.5.2

- Added support React-Native 0.50 and greater

## 0.5.1

- Bug fixes

## 0.5.0

- Multi-root workspaces support
- Debugging for Haxe project
- Some bugs fixed

## 0.4.4

- Fixed issue with Run iOS on device

## 0.4.3

- Added custom packager port support
- Added separate channels for logs output
- Added Reload App and Open Dev Menu commands
- Added launch options to attach to remote packager

## 0.4.2

- Fixed annoying error message when app's entry point is not `index.<platform>.js`
- Added `runArguments` [configuration option](doc/customization.md#specifying-custom-arguments-for-react-native-run--command) to allow passing custom arguments to `react-native run-*` commands
- Reorganized documentation structure
- Switched to direct usage of React Native CLI instead of `ideviceinstaller` to run iOS
- Fixed automatic enable of JS debugging on iOS simulator

## 0.4.1

- Added notice about `.vscode/.react` directory (#505)
- Fixed bug in typescript sourcemaps rewrite logic when project and vscode are on different drives
- Fixed regression causing `react-native` commands ran from command palette to fail
- Fixed regression causing debugging to fail when start debugging Expo project first time

## 0.4.0

- Fixed issue with infinite loops when reloading RN app
- Fixed compatibility issues with react-native >=0.45
- Added more robust sourcemaps support to enable Typescript debugging
- Added instructions to enable Flowtype intellisense
- Fixed error "Error processing 'continue'" appearing when reloading app while staying on breakpoint
- Added “scheme” option to `launch.json` to pass build scheme to xcodebuild
- Improved LogCat logging - now reusing existing output channel when possible
- Refactored extension to support debugging of Expo and CRNA apps better (#478)
- Added support for displaying Expo's QR code

## 0.3.2

- Rename launch.json snippets to make it easier to add React Native launch configurations to existing `launch.json`
- Fix regressions in app worker introduced after moving to 'node2' debugger
- Fix bug with loading assets in exponent and upgrade XDL
- Prevent unhandled rejection warnings to be logged to debug console when breakpoints are not set up successfully
- Prefer `xcworkspace` files over `xcodeproj` when launching `xcodebuild`
- Updated README `.babelrc` instructions

## 0.3.1

- Fixed an issue when no .vscode folder is present in a project
- Added support for launch.json snippets

## 0.3.0

- Updated to use node2 debug engine instead of node. We now spawn a separate node process to run the app logic rather than using node's `vm` infrastructure.
- Fixed support for android variants
- Fixed the ability to open source files by tapping on stack frames when the app red-boxes

## 0.2.5

- Removed `require` from app worker context to work around change in node 7. `__debug__.require` is still present for applications which need it

## 0.2.4

- Allowed using this extension in a workspace with the react-native project in a subfolder.
- Ignore references to inline sourcemaps, in the hopes of finding another reference to a map file
- Exposed `react-native-tools.showInternalLogs` and `react-native-tools.logLevel` to print additional output for debugging issues with the extension.
- Added CHANGELOG.md!

## 0.2.3

- Added a workaround for max-stack issues with react-native 0.37
