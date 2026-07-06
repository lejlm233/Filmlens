# Filmlens

A mobile camera application built with [Kivy](https://kivy.org/) and [KivyMD](https://github.com/kivymd/KivyMD), featuring real-time camera filters (LUTs), film-roll-style photo organization, and a classic camera UI inspired by film photography.

## Features

- **Real-time camera preview** with LUT-based color grading
- **30+ built-in film presets** inspired by classic films
- **Film roll gallery** — organize photos into virtual rolls
- **Custom LUT import** — create and apply your own color lookup tables
- **Multiple camera UI styles** — Simple, Classic, Metal
- **Wi-Fi WebDAV transfer** — sync photos to your NAS or cloud storage
- **PRO subscription** — optional in-app purchase for premium presets

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **UI Framework** | Kivy + KivyMD 2.x |
| **Camera** | CameraX (Android) / Camera4Kivy |
| **Image Processing** | OpenCV, Pillow, Pillow-LUT |
| **Storage** | WebDAV (webdav4), local filesystem |
| **Auth** | PBKDF2 + AES-256-GCM encrypted local credentials |

## Building

### Prerequisites

- Python 3.x
- [Buildozer](https://github.com/kivy/buildozer) (for Android builds)
- Android SDK / NDK (managed by Buildozer)

### Setup

```bash
git clone https://github.com/your-username/Filmlens.git
cd Filmlens

# Copy the example config and fill in your own values
cp Logic/config_local.example.py Logic/config_local.py
```

Edit `Logic/config_local.py` or set environment variables with your own API endpoints and contact info.

### Build APK

```bash
buildozer android debug
```

## Configuration

Sensitive configuration (API endpoints, contact email, backend URLs) is managed through **environment variables** or a local `config_local.py` (gitignored). See `Logic/config.py` for available settings.

| Environment Variable | Description | Default |
|---------------------|-------------|---------|
| `FILMLENS_API_BASE` | Backend API base URL | `https://api.example.com` |
| `FILMLENS_API_HOST` | Connectivity check host | `api.example.com` |
| `FILMLENS_WEB_BASE` | Frontend web base URL | `https://www.example.com` |
| `FILMLENS_CONTACT_EMAIL` | Contact email shown in-app | `contact@example.com` |
| `FILMLENS_WEBDAV_ADDR` | WebDAV default address | (empty) |
| `FILMLENS_XHS_URL` | Xiaohongshu social link | (empty) |

## License

[MIT](LICENSE) © Filmlens
