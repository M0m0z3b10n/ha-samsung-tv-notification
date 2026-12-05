"""Constants for the Samsung TV Notification integration."""

DOMAIN = "samsung_tv_notification"
NAME = "Samsung TV Notification"
VERSION = "1.0.4"

DEFAULT_PORT = 9197
DEFAULT_DURATION = 15
DEFAULT_STYLE = "dark"
DEFAULT_FONT_SIZE = 40

CONF_HOST = "host"
CONF_PORT = "port"
CONF_NAME = "name"
CONF_DURATION = "duration"
CONF_FONT_SIZE = "font_size"

ATTR_HOST = "host"
ATTR_MESSAGE = "message"
ATTR_TITLE = "title"
ATTR_IMAGE_URL = "image_url"
ATTR_VIDEO_URL = "video_url"
ATTR_DURATION = "duration"
ATTR_STYLE = "style"
ATTR_FONT_SIZE = "font_size"

SERVICE_SEND_NOTIFICATION = "send_notification"
SERVICE_CLEAR_NOTIFICATION = "clear_notification"
