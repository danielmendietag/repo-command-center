# Mobile Release & Store Governance

Read only when platform detection says the repo is mobile. Drives tab 7 and
reframes tab 4's readiness percentage around store submission rather than
deployment.

## Why this tab is different

Web release readiness is mostly about the team's own standards. Store readiness
has an external gatekeeper with published, enforced rules — which means most of
this tab *is* objectively checkable, and rejections are predictable. Treat this
as the most evidence-grounded readiness assessment in the whole report, and
resist softening it.

---

## iOS — what to read

| Item | Where | Flag if |
|---|---|---|
| Bundle identifier | `Info.plist` / `project.pbxproj` | Placeholder (`com.example.*`), mismatched across targets |
| Version + build | `CFBundleShortVersionString`, `CFBundleVersion` | Build number not incremented, version `1.0.0` on a mature repo |
| Signing | `project.pbxproj`, provisioning profiles, `ExportOptions.plist` | Automatic signing in CI, missing distribution profile |
| Permission strings | `NS*UsageDescription` keys | Permission used in code with no usage string — **guaranteed rejection** |
| Privacy manifest | `PrivacyInfo.xcprivacy` | Missing, or required-reason APIs undeclared |
| ATS | `NSAppTransportSecurity` | `NSAllowsArbitraryLoads: true` without justification |
| Encryption declaration | `ITSAppUsesNonExemptEncryption` | Absent — blocks TestFlight distribution |
| Capabilities | `*.entitlements` | Entitlements requested but unused, push without APNs setup |
| Assets | `Assets.xcassets` | Missing icon sizes, no launch screen |
| Deployment target | `IPHONEOS_DEPLOYMENT_TARGET` | Below currently supported minimum |
| Fastlane | `fastlane/Fastfile`, `Appfile`, `Matchfile` | Absent → manual submission risk |

Cross-check permissions against actual usage:
```bash
grep -rn "AVCaptureDevice\|CLLocationManager\|PHPhotoLibrary\|CNContactStore" --include=*.swift
grep -n "UsageDescription" ios/Runner/Info.plist Info.plist 2>/dev/null
```
Every API in the first list needs a matching string in the second. This single
mismatch is the most common avoidable rejection.

## Android — what to read

| Item | Where | Flag if |
|---|---|---|
| Application ID | `build.gradle` | Placeholder or mismatched flavors |
| Version | `versionCode`, `versionName` | Code not incremented |
| Signing | `signingConfigs`, keystore refs | Keystore committed to the repo — **critical**, treat as a security finding too |
| Target SDK | `targetSdkVersion` | Below Play's current minimum (rises annually — verify) |
| Permissions | `AndroidManifest.xml` | Dangerous permissions unused in code; `QUERY_ALL_PACKAGES` without declared justification |
| Data safety | Play Console form, SDK inventory | Third-party SDKs collecting data undeclared |
| Bundle format | Gradle config | Building APK rather than AAB for Play |
| ProGuard/R8 | `proguard-rules.pro` | Minification off for release |
| Backup rules | `android:allowBackup` | `true` for an app handling sensitive data |

## Flutter / React Native

Check both native folders above, plus:
- `pubspec.yaml` / `package.json` version alignment with native version fields
- Plugins requiring native permissions the manifests don't declare
- `flutter build --release` config, obfuscation flags
- Codepush/OTA update usage — Apple restricts what may change post-review

---

## TestFlight readiness (iOS)

Distinct from App Store readiness and worth separating in the tab, since teams
often need TestFlight weeks before submission:

1. Valid distribution certificate and provisioning profile
2. Build uploaded with an incremented build number
3. Export compliance answered (`ITSAppUsesNonExemptEncryption`)
4. Beta App Description and test instructions prepared
5. External testing requires Beta App Review — internal (up to 100 Apple IDs
   on the team) does not
6. Builds expire after 90 days
7. Crash reporting wired before distributing to testers

Verify current Apple limits and requirements if the user is close to
submission — App Store Review Guidelines change and this list is a starting
point, not an authority.

---

## Governance signals

Beyond a single submission, assess whether releasing is *repeatable*:

- Release automation present (Fastlane, Codemagic, Bitrise, App Center, GH
  Actions with signing) vs manual Xcode uploads
- Signing assets managed (Match, encrypted repo, keychain in CI) vs on one
  developer's laptop — this is a bus-factor finding worth surfacing
- Staged rollout / phased release configured
- Crash reporting and analytics wired (Crashlytics, Sentry, App Center)
- Store metadata versioned in-repo (screenshots, descriptions, changelogs)
- Deep link and universal link validation files (`apple-app-site-association`,
  `assetlinks.json`)

## Presenting the tab

Two blocks: **Blocking** (will cause rejection or prevent upload) and
**Governance** (won't block this release but makes the next one expensive).
Give each item a status pill, the file that evidences it, and the fix.

The readiness percentage in tab 4 should be driven primarily by the blocking
block — a repo with five blocking issues is not 80% ready no matter how clean
its architecture is.
