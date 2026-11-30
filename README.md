# Samsung TV Notification (Home Assistant Integration)

Custom component for Home Assistant to display dynamic on-screen notifications, custom images, and video clips on modern Samsung Smart TVs (Tizen OS / DLNA MediaRenderer).

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=M0m0z3b10n&repository=ha-samsung-tv-notification&category=integration)

---

## Features

- **Text Notifications:** Generates a custom 1080p on-screen card displaying your custom text, title/badge, and adjustable font size (default: 60px).
- **Image Notifications:** Displays or embeds snapshot pictures (e.g., doorbell camera snapshots).
- **Video Notifications:** Plays MP4 video clips or camera event videos directly on screen.
- **Local Network Streaming:** Served natively through Home Assistant's internal HTTP server.
- **Multiple Visual Styles:** Choose from `dark`, `doorbell`, `alert`, or `light`.
- **HACS Compatible:** Easily installable and manageable as a custom repository.

---

## Installation

### Method 1: One-Click HACS (Recommended)

Click the button below to open the repository directly inside your Home Assistant instance:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=M0m0z3b10n&repository=ha-samsung-tv-notification&category=integration)

Or manually:
1. In Home Assistant, open **HACS** > **Integrations**.
2. Click the three dots in the top right corner and choose **Custom repositories**.
3. Add the repository URL: `https://github.com/M0m0z3b10n/ha-samsung-tv-notification`
4. Select category: **Integration**.
5. Click **Download**, then restart Home Assistant.

### Method 2: Manual Installation
1. Copy the `custom_components/samsung_tv_notification` folder into your Home Assistant `<config>/custom_components/` directory.
2. Restart Home Assistant.

---

## Configuration

1. In Home Assistant, navigate to **Settings** > **Devices & Services**.
2. Click **Add Integration** and search for **Samsung TV Notification**.
3. Enter your TV IP address (e.g., `192.168.0.116`) and assign a name.

---

## Automation Examples

### 1. Basic Text Notification
```yaml
action: samsung_tv_notification.send_notification
data:
  message: "Le dîner est prêt !"
  title: "Maison"
  duration: 15
  style: "dark"
```

### 2. Doorbell Notification with Camera Snapshot
```yaml
alias: "Alerte Sonnette TV"
trigger:
  - platform: state
    entity_id: binary_sensor.doorbell_ringing
    to: "on"
action:
  - action: camera.snapshot
    target:
      entity_id: camera.doorbell
    data:
      filename: "/config/www/snapshots/doorbell.jpg"
  - action: samsung_tv_notification.send_notification
    data:
      title: "Sonnette"
      message: "Quelqu'un sonne à la porte d'entrée"
      image_url: "http://homeassistant.local:8123/local/snapshots/doorbell.jpg"
      style: "doorbell"
      duration: 20
```

### 3. Video Clip Playback
```yaml
action: samsung_tv_notification.send_notification
data:
  title: "Caméra Jardin"
  message: "Mouvement détecté"
  video_url: "http://homeassistant.local:8123/local/videos/motion.mp4"
```

---

## Services

- `samsung_tv_notification.send_notification`: Send on-screen notification (text, image, or video).
- `samsung_tv_notification.clear_notification`: Stop current notification playback.
