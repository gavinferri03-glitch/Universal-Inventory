
# Universal Inventory

A mobile-first inventory management platform.

## Planned features
- Dashboard
- Product management
- Warehouse management
- Stock receiving and issuing
- Stock movement history
- Suppliers and customers
- Reports and analytics
- User and role management

## Technology
- Flutter mobile application
- Python FastAPI backend
- PostgreSQL database
- GitHub Actions for Android builds

## Project status
Foundation setup in progress.

## Google AdMob

The Android app initializes Google Mobile Ads with the configured AdMob app ID
and displays an adaptive banner above the dashboard navigation. Debug builds
use Google's test banner unit ID. Release builds keep the banner hidden until
your AdMob banner unit ID is provided:

```sh
flutter build apk --dart-define=ADMOB_BANNER_AD_UNIT_ID=ca-app-pub-.../...
```

Set `ADMOB_APP_ID` in the build environment only when overriding the configured
app ID for a different AdMob app.
