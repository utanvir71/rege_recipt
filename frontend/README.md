# RageReceipt Frontend

Flutter web/PWA shell for the RageReceipt MVP.

## Run

```bash
/Users/tanvir/dev/flutter/bin/flutter pub get
/Users/tanvir/dev/flutter/bin/flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:8000/api
```

The Phase 0 frontend checks the backend health route only. Receipt generation,
payments, auth, and public sharing are intentionally left for later phases.
