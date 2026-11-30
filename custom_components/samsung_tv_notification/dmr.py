"""UPnP / DLNA AVTransport Controller for Samsung Smart TVs."""

import logging
import html
import aiohttp

_LOGGER = logging.getLogger(__name__)


def _build_didl_metadata(media_url: str, media_type: str, title: str) -> str:
    """Build DIDL-Lite XML metadata for DLNA."""
    safe_title = html.escape(title)
    safe_url = html.escape(media_url)

    if media_type == "video":
        item_class = "object.item.videoItem"
        protocol_info = "http-get:*:video/mp4:DLNA.ORG_PN=AVC_MP4_BL_CIF15_AAC_520;DLNA.ORG_OP=01;DLNA.ORG_FLAGS=01700000000000000000000000000000"
    else:
        item_class = "object.item.imageItem.photo"
        protocol_info = "http-get:*:image/jpeg:DLNA.ORG_PN=JPEG_LRG;DLNA.ORG_OP=01;DLNA.ORG_FLAGS=01700000000000000000000000000000"

    didl = (
        f'<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" '
        f'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/" '
        f'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        f'xmlns:sec="http://www.sec.co.kr/">'
        f'<item id="0" parentID="-1" restricted="1">'
        f'<upnp:class>{item_class}</upnp:class>'
        f'<dc:title>{safe_title}</dc:title>'
        f'<res protocolInfo="{protocol_info}">{safe_url}</res>'
        f'</item>'
        f'</DIDL-Lite>'
    )
    return html.escape(didl)


async def _async_send_soap_action(
    session: aiohttp.ClientSession,
    host: str,
    port: int,
    action: str,
    body_xml: str,
    timeout: int = 10,
) -> str:
    """Send a UPnP SOAP action to the Samsung TV AVTransport service."""
    url = f"http://{host}:{port}/upnp/control/AVTransport1"
    soap = (
        f'<?xml version="1.0" encoding="utf-8"?>'
        f'<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
        f's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">'
        f'<s:Body>'
        f'<u:{action} xmlns:u="urn:schemas-upnp-org:service:AVTransport:1">'
        f'<InstanceID>0</InstanceID>'
        f'{body_xml}'
        f'</u:{action}>'
        f'</s:Body>'
        f'</s:Envelope>'
    )
    headers = {
        "SOAPAction": f'"urn:schemas-upnp-org:service:AVTransport:1#{action}"',
        "Content-Type": 'text/xml; charset="utf-8"',
    }

    try:
        async with session.post(url, data=soap.encode("utf-8"), headers=headers, timeout=timeout) as resp:
            text = await resp.text()
            if resp.status != 200:
                _LOGGER.error("UPnP SOAP action %s failed with status %s: %s", action, resp.status, text)
                raise RuntimeError(f"SOAP error {resp.status}: {text}")
            return text
    except Exception as err:
        _LOGGER.error("Failed to send UPnP SOAP action %s to %s:%s: %s", action, host, port, err)
        raise


async def async_play_media(
    session: aiohttp.ClientSession,
    host: str,
    port: int,
    media_url: str,
    media_type: str = "image",
    title: str = "Notification",
) -> bool:
    """Send SetAVTransportURI and Play commands to Samsung TV."""
    didl_metadata = _build_didl_metadata(media_url, media_type, title)
    set_uri_body = (
        f"<CurrentURI>{html.escape(media_url)}</CurrentURI>"
        f"<CurrentURIMetaData>{didl_metadata}</CurrentURIMetaData>"
    )

    _LOGGER.debug("Setting AVTransport URI for %s (%s) on %s:%s", media_url, media_type, host, port)
    await _async_send_soap_action(session, host, port, "SetAVTransportURI", set_uri_body, timeout=12)

    _LOGGER.debug("Sending Play action to %s:%s", host, port)
    await _async_send_soap_action(session, host, port, "Play", "<Speed>1</Speed>", timeout=10)
    return True


async def async_stop(
    session: aiohttp.ClientSession,
    host: str,
    port: int,
) -> bool:
    """Send Stop command to Samsung TV."""
    try:
        _LOGGER.debug("Sending Stop action to %s:%s", host, port)
        await _async_send_soap_action(session, host, port, "Stop", "", timeout=5)
        return True
    except Exception as err:
        _LOGGER.warning("Stop action failed or not needed on %s:%s: %s", host, port, err)
        return False


async def async_check_device(
    session: aiohttp.ClientSession,
    host: str,
    port: int,
) -> bool:
    """Verify that the Samsung TV UPnP DMR service is reachable."""
    url = f"http://{host}:{port}/dmr"
    try:
        async with session.get(url, timeout=4) as resp:
            if resp.status == 200:
                content = await resp.text()
                return "Samsung" in content or "MediaRenderer" in content
            return False
    except Exception:
        return False
