# SmartRobor Mobile App (`mobile_app`)

Flutter cross-platform client module for **SmartRobor**.

> **Current Implementation Status:** `mobile_app` currently contains the **default Flutter starter counter demo** ([`lib/main.dart`](lib/main.dart)) and starter widget test ([`test/widget_test.dart`](test/widget_test.dart)). Authentication, business project onboarding, GPS pickers, and Spring Boot API integration are planned for upcoming sprints.

---

## 1. Versions & Tooling

| Tool / SDK | Version | Source of Truth |
| --- | --- | --- |
| Flutter SDK | `3.47.1` (exact pin) | [`Dockerfile`](Dockerfile), [`.fvmrc`](.fvmrc) |
| Dart SDK | `3.13.1` bundled (`sdk: ^3.12.2` constraint) | [`Dockerfile`](Dockerfile), [`pubspec.yaml`](pubspec.yaml) |
| Lockfile Enforcement | `pubspec.lock` | [`pubspec.lock`](pubspec.lock) |
| Production Web Server | `nginx:1.27-alpine` | [`Dockerfile`](Dockerfile), [`nginx.conf`](nginx.conf) |

---

## 2. Docker Web Preview (Pinned Toolchain)

Root [`compose.yaml`](../compose.yaml) runs Flutter `3.47.1` as non-root user `flutter` (UID `10001`), mounting only `lib/`, `test/`, and `web/` so host `.dart_tool/` paths do not corrupt Linux container caches.

From the repository root:

```powershell
docker compose up -d --build mobile_app
```

- **Flutter Web Preview URL:** `http://127.0.0.1:3000` (or `http://localhost:3000`)
- **CORS:** Both `http://localhost:3000` and `http://127.0.0.1:3000` are included in the Spring Boot default `CORS_ALLOWED_ORIGINS`.

### Running Verification Inside Docker

```powershell
docker compose exec mobile_app flutter --version
docker compose exec mobile_app dart --version
docker compose exec mobile_app flutter pub get --enforce-lockfile
docker compose exec mobile_app flutter analyze
docker compose exec mobile_app flutter test
docker compose exec mobile_app flutter build web --release
```

### Production Web Image (Nginx)

[`Dockerfile`](Dockerfile) provides a `runtime` target (`nginx:1.27-alpine`) with SPA fallback routing in [`nginx.conf`](nginx.conf):

```powershell
docker build --target runtime -t smartrobor-mobile-web-prod ./mobile_app
```

---

## 3. Native Flutter Setup (Android & iOS)

> **Platform Limitation:** The Docker container provides **Flutter Web preview, `flutter analyze`, `flutter test`, and `flutter build web`** only. It does **not** include Android SDK/NDK, USB passthrough, or macOS/Xcode toolchains and does not replace native Android or iOS builds.

### Install Matching Flutter `3.47.1` on Host

From `mobile_app/`:

```powershell
# Using FVM (reads mobile_app/.fvmrc -> 3.47.1)
fvm use
fvm flutter pub get --enforce-lockfile
fvm flutter analyze
fvm flutter test
```

*(If Flutter `3.47.1` is installed globally on `PATH`, run `flutter` directly without `fvm`.)*

### Android Emulator Development

1. Start an Android Virtual Device (AVD) in Android Studio.
2. Confirm device detection: `flutter devices`
3. Launch app: `flutter run -d <emulator-id>`
4. When connecting to a Spring Boot backend running on your host (`8080`), Android emulators reach host loopback via `http://10.0.2.2:8080`.

### Android Physical Device (USB)

1. Enable **USB Debugging** on the device and connect via USB.
2. Verify detection: `flutter devices`
3. Forward local backend port over ADB if developing against localhost:
   ```powershell
   adb reverse tcp:8080 tcp:8080
   ```
4. Launch app pointing to the forwarded host port (default Android URL uses emulator-only `10.0.2.2`):
   ```powershell
   flutter run -d <device-id> --dart-define=API_BASE_URL=http://127.0.0.1:8080
   ```

### iOS Simulator / Device (macOS Only)

Requires macOS with Xcode and CocoaPods installed:

```bash
flutter run -d ios
```
