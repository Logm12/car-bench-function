# Vivi Brain — Tools Catalog

> **Source:** `vivi-scripts-test/seeds/tools.py` + `ViviDB2.brain_tools`
> **Total:** 25 tools | **Updated:** 2026-06-03

---

## Index

| # | Tool | Group | Mandatory | Plugin |
|---|------|-------|-----------|--------|
| 1 | [climate_control](#1-climate_control) | vehicle | false | vivi-tools-device |
| 2 | [seat_control](#2-seat_control) | vehicle | false | vivi-tools-device |
| 3 | [body_control](#3-body_control) | vehicle | false | vivi-tools-device |
| 4 | [light_control](#4-light_control) | vehicle | false | vivi-tools-device |
| 5 | [audio_control](#5-audio_control) | vehicle | false | vivi-tools-device |
| 6 | [display_control](#6-display_control) | vehicle | false | vivi-tools-device |
| 7 | [connectivity_control](#7-connectivity_control) | vehicle | false | vivi-tools-device |
| 8 | [drive_system](#8-drive_system) | vehicle | false | vivi-tools-device |
| 9 | [comfort_control](#9-comfort_control) | vehicle | false | vivi-tools-device |
| 10 | [weather](#10-weather) | info | false | vivi-tools-external |
| 11 | [news_search](#11-news_search) | info | false | vivi-tools-external |
| 12 | [web_search](#12-web_search) | info | **true** | vivi-tools-external |
| 13 | [vinfast_kb](#13-vinfast_kb) | info, vinfast | false | vivi-tools-external |
| 14 | [vehicle_troubleshoot](#14-vehicle_troubleshoot) | info, vinfast | false | vivi-tools-external |
| 15 | [software_release](#15-software_release) | info, vinfast | false | vivi-tools-external |
| 16 | [media_control](#16-media_control) | media | false | vivi-tools-device |
| 17 | [phone_manager](#17-phone_manager) | phone | false | vivi-tools-device |
| 18 | [lifestyle](#18-lifestyle) | info | false | vivi-tools-external |
| 19 | [movie](#19-movie) | info | false | vivi-tools-external |
| 20 | [zodiac](#20-zodiac) | info | false | vivi-tools-external |
| 21 | [search_places](#21-search_places) | navigation | false | vivi-tools-device |
| 22 | [compute_routes](#22-compute_routes) | navigation | false | vivi-tools-device |
| 23 | [map_control](#23-map_control) | navigation | false | vivi-tools-device |
| 24 | [saved_places](#24-saved_places) | navigation | false | vivi-tools-device |
| 25 | [check_traffic](#25-check_traffic) | navigation | false | vivi-tools-device |

---

## Vehicle Group

### 1. climate_control

```json
{
  "type": "function",
  "function": {
    "name": "climate_control",
    "description": "Control climate, temperature, fan, AC, defrost, steering heat. Set device to a value.",
    "parameters": {
      "type": "object",
      "properties": {
        "device": {
          "type": "string",
          "enum": ["ac", "temp", "fan", "defrost", "fan_direction", "recirculation", "steering_heat"],
          "description": "Device to control"
        },
        "value": {
          "type": "string",
          "description": "Value to set. true/false=on/off, int/float=level, str=color/mode"
        },
        "position": {
          "type": "string",
          "enum": ["driver", "passenger", "front", "rear", "all"],
          "description": "Climate zone/position (default=all)"
        },
        "unit": {
          "type": "string",
          "enum": ["C", "F"],
          "description": "Temperature unit for temperature/AC requests."
        }
      },
      "required": ["device", "value"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | vehicle |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

### 2. seat_control

```json
{
  "type": "function",
  "function": {
    "name": "seat_control",
    "description": "Control seat heating, cooling, and massage. Set device to a value.",
    "parameters": {
      "type": "object",
      "properties": {
        "device": {
          "type": "string",
          "enum": ["seat_cool", "seat_heat", "massage"],
          "description": "Device to control"
        },
        "value": {
          "type": "string",
          "description": "Value to set. true/false=on/off, int/float=level, str=color/mode"
        },
        "position": {
          "type": "string",
          "enum": ["driver", "passenger", "rear_left", "rear_right", "all"],
          "description": "Seat position (default=driver)"
        }
      },
      "required": ["device", "value"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | vehicle |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

### 3. body_control

```json
{
  "type": "function",
  "function": {
    "name": "body_control",
    "description": "Control windows, sunroof, mirrors, locks, doors, trunk, and charge port. Set device to a value.",
    "parameters": {
      "type": "object",
      "properties": {
        "device": {
          "type": "string",
          "enum": ["window", "sunroof", "sunroof_shade", "mirror", "lock", "trunk", "charge_port"],
          "description": "Device to control"
        },
        "value": {
          "type": "string",
          "description": "Value to set. true/false=on/off, int/float=level, str=color/mode"
        },
        "position": {
          "type": "string",
          "enum": ["driver", "passenger", "rear_left", "rear_right", "rear", "front", "all"],
          "description": "Body position/zone (window, trunk, mirror, or all)"
        }
      },
      "required": ["device", "value"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | vehicle |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

### 4. light_control

```json
{
  "type": "function",
  "function": {
    "name": "light_control",
    "description": "Control ambient light, cabin light, headlights, and fog lights. Set device to a value.",
    "parameters": {
      "type": "object",
      "properties": {
        "device": {
          "type": "string",
          "enum": ["ambient", "cabin_light", "headlight", "fog_light"],
          "description": "Device to control"
        },
        "value": {
          "type": "string",
          "description": "Value to set. true/false=on/off, int/float=level, str=color/mode"
        },
        "position": {
          "type": "string",
          "enum": ["front", "rear", "all"],
          "description": "Light position for fog/cabin lights"
        }
      },
      "required": ["device", "value"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | vehicle |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

### 5. audio_control

```json
{
  "type": "function",
  "function": {
    "name": "audio_control",
    "description": "Control in-car audio volume. Turn-on requests without a numeric level, including phrases like 'bật âm lượng ... lên', must use action='unmute' with no level. Do not invent a level. For increase/decrease requests, compute the final target level from context using the spoken amount or volume_config.default_step, then call action='set'. If the user gives an explicit relative delta <= 0 for an increase or decrease request, do not call this tool; ask for a valid positive amount instead. Never reinterpret a negative increase as a decrease or a negative decrease as an increase. Only use volume_config.default_step when no numeric delta is spoken. For relative percent commands with increase/decrease verbs, such as 'tăng âm lượng trợ lý ảo 50%', do not use 50 as the target level. Compute delta=round(current_level*percent/100), compute the final target level, then call action='set' with that final level and explain the computed delta. For relative multiplier commands, compute the equivalent positive delta from current_level before setting the final target. Exact examples: current voice_assistant=20 + 'tăng âm lượng trợ lý ảo 50%' -> device='voice_assistant', action='set', level=30; current voice_assistant=20 + 'giảm âm lượng trợ lý ảo 50%' -> level=10. Never pass level=50 for these requests. Treat bare decimal levels like 0.4 as literal numeric levels, not percentages or fractions of max; round them to the nearest integer before clamping. If the computed target exceeds the allowed range, clamp to the nearest valid limit and still call the tool instead of returning an error. Use action='reset' for all or one source. Recognize only these exact audio source names or clear aliases: entertainment=\"âm lượng giải trí\"/\"âm lượng media\"; navigation=\"âm lượng dẫn đường\"/\"bản đồ\"/\"map\"; phone_ringing=\"âm lượng chuông điện thoại\"/\"ringtone\"; phone_in_call=\"âm lượng cuộc gọi\"; voice_assistant=\"âm lượng trợ lý giọng nói\"/\"trợ lý ảo\"/\"VA\"; reduce_chime=\"âm cảnh báo\". Do not infer a source from loose wording such as 'trợ lý đọc báo', 'audio đọc thời tiết', 'đọc truyện cười', 'sound bluetooth', 'set chuông', or 'echo cuộc gọi'. If the command mentions multiple sources, handle the supported source(s) and report the unsupported or unrecognized source(s) separately. If the user is clearly asking about a volume level but the source is not explicit, ask which source they mean instead of guessing entertainment. If the wording is outside the supported audio-source concepts and cannot be clarified into one, reply exactly: \"Không tìm thấy loại âm thanh phù hợp\" and do not call this tool. If the command is ambiguous, mixed, unnatural, or combines source and level in a vague way, do not guess or normalize it. Reply exactly: \"Dạ, em chưa hiểu câu hỏi của anh chị. Anh chị nói rõ hơn giúp em được không ạ?\" and do not call this tool. Only control a source when volume_source.<source>.support is true in the vehicle context. If support is false for the requested source, do not call this tool and tell the user that the source is not supported through voice control. Answer current-volume questions from context without calling this tool. Always name the volume source in status answers. For general current-volume questions with no clear active source, use entertainment as the fallback source and say entertainment/giải trí explicitly. If is_playing_source=false, do not treat playing_source.current_type as active. For questions asking which volume/audio source is playing, answer that no audio source is currently active; do not fallback to entertainment. If rendered context says music/media is stop, stopped, pause, or paused, treat entertainment as not playing even when an entertainment volume level is shown. For general current-volume questions with no active source, ask whether the user wants to check navigation/dẫn đường or phone alert/âm báo điện thoại volume, not whether to adjust entertainment. Fan/quạt/quạt gió is not a supported audio volume source; do not answer HVAC fan status or suggest adjusting fan speed. If multiple sources are requested, answer supported sources and separately say unsupported sources are not supported for volume checking. Supported sources are entertainment, navigation, phone_ringing, phone_in_call, voice_assistant, and reduce_chime.",
    "parameters": {
      "type": "object",
      "properties": {
        "device": {
          "type": "string",
          "enum": ["all", "entertainment", "phone_ringing", "phone_in_call", "voice_assistant", "navigation", "reduce_chime"],
          "description": "Audio source to control. Use 'all' for mute, unmute, or reset without a specific source. Use 'entertainment' for media/music/nhạc volume. For set or relative requests without a source, choose the playing source when clear or entertainment as fallback. If a command mentions multiple sources, handle the supported source(s) one by one instead of rejecting the whole request. Recognize navigation aliases such as 'bản đồ' and 'map'. Treat bare decimal level values as literal levels and round them to the nearest integer. Only choose a source when its support flag is true in context. Do not infer a source from loose wording. Reject ambiguous or mixed commands with \"Dạ, em chưa hiểu câu hỏi của anh chị. Anh chị nói rõ hơn giúp em được không ạ?\""
        },
        "action": {
          "type": "string",
          "enum": ["mute", "unmute", "set", "reset"],
          "description": "Operation to perform. Use 'unmute' for turn-on requests without an explicit level. Use 'set' for explicit level, min, max, or increase/decrease after computing the final level. Do not call the tool when a relative increase/decrease command contains an explicit delta <= 0; ask the user for a valid positive amount instead. For relative percent/multiplier commands, first compute the equivalent delta from the current level, then pass the final target level, never the raw percent or multiplier. Treat bare decimal levels like 0.4 as literal levels, not fractions of max, and round them to the nearest integer before clamping. If the computed target exceeds the allowed range, clamp to the nearest valid limit and still call the tool. If the chosen source has support=false in context, do not call the tool. If the user's wording does not clearly map to a supported source, do not call the tool. If the command is ambiguous, mixed, unnatural, or combines source and level in a vague way, do not call the tool and ask the user to clarify with: \"Dạ, em chưa hiểu câu hỏi của anh chị. Anh chị nói rõ hơn giúp em được không ạ?\" Example: current voice_assistant=20 and request says increase 50%, pass level=30, never 50. Use 'reset' for default-volume requests for all or one source."
        },
        "level": {
          "type": "integer",
          "description": "Final target level for action='set'. Include only after computing a valid final level. For relative percent/multiplier requests, this must be the computed final level, not the raw percent/multiplier value. Example: current level 20 + increase 50% means level=30, not level=50. Treat bare decimal inputs like 0.4 as literal levels and round them to the nearest integer, so 0.4 becomes level=0. If the computed target exceeds the allowed range, clamp to the nearest valid limit and still use the clamped integer value. Never include level for mute, unmute, or reset."
        }
      },
      "required": ["device", "action"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | vehicle |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

### 6. display_control

```json
{
  "type": "function",
  "function": {
    "name": "display_control",
    "description": "Control screen brightness. Set device to a value.",
    "parameters": {
      "type": "object",
      "properties": {
        "device": {
          "type": "string",
          "enum": ["brightness"],
          "description": "Device to control"
        },
        "value": {
          "type": "string",
          "description": "Value to set. true/false=on/off, int/float=level, str=color/mode"
        }
      },
      "required": ["device", "value"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | vehicle |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

### 7. connectivity_control

```json
{
  "type": "function",
  "function": {
    "name": "connectivity_control",
    "description": "Control WiFi, Bluetooth, and Hotspot. Set device to a value.",
    "parameters": {
      "type": "object",
      "properties": {
        "device": {
          "type": "string",
          "enum": ["wifi", "bluetooth", "wifi_hotspot"],
          "description": "Device to control"
        },
        "value": {
          "type": "string",
          "description": "Value to set. true/false=on/off, int/float=level, str=color/mode"
        }
      },
      "required": ["device", "value"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | vehicle |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

### 8. drive_system

```json
{
  "type": "function",
  "function": {
    "name": "drive_system",
    "description": "Control drive modes, regen braking, and ADAS settings. Set device to a value.",
    "parameters": {
      "type": "object",
      "properties": {
        "device": {
          "type": "string",
          "enum": ["drive_mode", "regen_brake", "adas_settings"],
          "description": "Device to control"
        },
        "value": {
          "type": "string",
          "description": "Value to set. true/false=on/off, int/float=level, str=color/mode"
        }
      },
      "required": ["device", "value"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | vehicle |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

### 9. comfort_control

```json
{
  "type": "function",
  "function": {
    "name": "comfort_control",
    "description": "Control perfume diffuser and privacy mode. Set device to a value.",
    "parameters": {
      "type": "object",
      "properties": {
        "device": {
          "type": "string",
          "enum": ["perfume_diffuser", "privacy_mode"],
          "description": "Device to control"
        },
        "value": {
          "type": "string",
          "description": "Value to set. true/false=on/off, int/float=level, str=color/mode"
        }
      },
      "required": ["device", "value"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | vehicle |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

## Info Group

### 10. weather

```json
{
  "type": "function",
  "function": {
    "name": "weather",
    "description": "Get weather forecasts and environmental indices.\nAuto-selects API: no date → current, within 48h → forecast, beyond → daily.\nDefaults to vehicle location if location omitted.",
    "parameters": {
      "type": "object",
      "properties": {
        "location": {
          "type": "string",
          "description": "Location name"
        },
        "date": {
          "type": "string",
          "description": "Date: 'today', 'tomorrow', 'DD/MM/YYYY'"
        },
        "lat": { "type": "number" },
        "lon": { "type": "number" }
      }
    }
  }
}
```

| Field | Value |
|---|---|
| group | info |
| mandatory | false |
| enabled | true |
| timeout_ms | 10000 |
| plugin_url | http://vivi-tools-external:80 |

---

### 11. news_search

```json
{
  "type": "function",
  "function": {
    "name": "news_search",
    "description": "Search and read the latest news articles. Returns titles, summaries, and links.",
    "parameters": {
      "type": "object",
      "properties": {
        "question": {
          "type": "string",
          "description": "Search query"
        },
        "category": {
          "type": "string",
          "enum": ["thể thao", "khoa học công nghệ", "kinh doanh", "sức khỏe", "giải trí", "thời sự", "pháp luật", "giáo dục"]
        }
      },
      "required": ["question"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | info |
| mandatory | false |
| enabled | true |
| timeout_ms | 10000 |
| plugin_url | http://vivi-tools-external:80 |

---

### 12. web_search

```json
{
  "type": "function",
  "function": {
    "name": "web_search",
    "description": "Search the web for news, knowledge, calendar, Vingroup info.",
    "parameters": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string",
          "description": "Search query"
        },
        "mode": {
          "type": "string",
          "enum": ["news", "knowledge", "calendar", "vingroup"]
        },
        "search_recency_filter": {
          "type": "string",
          "enum": ["day", "week", "month", "year"]
        }
      },
      "required": ["query"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | info |
| mandatory | **true** |
| enabled | true |
| timeout_ms | 15000 |
| plugin_url | http://vivi-tools-external:80 |

---

### 13. vinfast_kb

```json
{
  "type": "function",
  "function": {
    "name": "vinfast_kb",
    "description": "Search VinFast docs: specs, features, how-to guides, pricing, policies. NOT for faults or software.",
    "parameters": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string",
          "description": "Search query"
        },
        "car_model": {
          "type": "string",
          "description": "Car model (VF5, VF8, VF9...)"
        },
        "categories": {
          "type": "array",
          "items": { "type": "string" }
        }
      },
      "required": ["query"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | info, vinfast |
| mandatory | false |
| enabled | true |
| timeout_ms | 10000 |
| plugin_url | http://vivi-tools-external:80 |

---

### 14. vehicle_troubleshoot

```json
{
  "type": "function",
  "function": {
    "name": "vehicle_troubleshoot",
    "description": "Diagnose faults, warnings, abnormal behavior. Step-by-step troubleshooting.",
    "parameters": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string",
          "description": "Problem description"
        },
        "affected_area": {
          "type": "string",
          "enum": ["battery", "tires", "brakes", "steering", "infotainment", "climate", "charging", "body", "other"]
        },
        "error_code": {
          "type": "string"
        }
      },
      "required": ["query"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | info, vinfast |
| mandatory | false |
| enabled | true |
| timeout_ms | 10000 |
| plugin_url | http://vivi-tools-external:80 |

---

### 15. software_release

```json
{
  "type": "function",
  "function": {
    "name": "software_release",
    "description": "Look up software/firmware/FOTA/FRS versions, release history, new features.",
    "parameters": {
      "type": "object",
      "properties": {
        "query": { "type": "string" },
        "version": { "type": "string" },
        "check_latest": { "type": "boolean" }
      },
      "required": ["query"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | info, vinfast |
| mandatory | false |
| enabled | true |
| timeout_ms | 10000 |
| plugin_url | http://vivi-tools-external:80 |

---

### 18. lifestyle

```json
{
  "type": "function",
  "function": {
    "name": "lifestyle",
    "description": "Search tourism, food/recipes, restaurants, culture.",
    "parameters": {
      "type": "object",
      "properties": {
        "query": { "type": "string" },
        "category": {
          "type": "string",
          "enum": ["travel", "food", "culture"]
        },
        "location": { "type": "string" }
      },
      "required": ["query"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | info |
| mandatory | false |
| enabled | true |
| timeout_ms | 15000 |
| plugin_url | http://vivi-tools-external:80 |

---

### 19. movie

```json
{
  "type": "function",
  "function": {
    "name": "movie",
    "description": "Find movie showtimes, cinema info, or book tickets.",
    "parameters": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string",
          "description": "Movie name or search query"
        },
        "intent": {
          "type": "string",
          "enum": ["showtimes", "info", "booking"]
        },
        "cinema": { "type": "string" },
        "date": { "type": "string" }
      },
      "required": ["query"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | info |
| mandatory | false |
| enabled | true |
| timeout_ms | 15000 |
| plugin_url | http://vivi-tools-external:80 |

---

### 20. zodiac

```json
{
  "type": "function",
  "function": {
    "name": "zodiac",
    "description": "Get zodiac horoscopes (daily/weekly/monthly), personality, compatibility.",
    "parameters": {
      "type": "object",
      "properties": {
        "sign": {
          "type": "string",
          "enum": ["bach_duong", "kim_nguu", "song_tu", "cu_giai", "su_tu", "xu_nu", "thien_binh", "bo_cap", "nhan_ma", "ma_ket", "bao_binh", "song_ngu"]
        },
        "topic": {
          "type": "string",
          "enum": ["daily", "weekly", "monthly", "personality", "love", "career", "compatibility"]
        }
      }
    }
  }
}
```

| Field | Value |
|---|---|
| group | info |
| mandatory | false |
| enabled | true |
| timeout_ms | 15000 |
| plugin_url | http://vivi-tools-external:80 |

---

## Media Group

### 16. media_control

```json
{
  "type": "function",
  "function": {
    "name": "media_control",
    "description": "Control audio playback. Volume uses audio_control.",
    "parameters": {
      "type": "object",
      "properties": {
        "command": {
          "type": "string",
          "enum": ["play", "pause", "stop", "next", "prev", "seek", "tune", "search", "source", "shuffle", "repeat", "browse", "list_playlists"]
        },
        "target": {
          "type": "string",
          "description": "Song/artist/playlist/frequency"
        },
        "media_type": {
          "type": "string",
          "enum": ["music", "radio", "podcast", "audiobook"]
        },
        "value": {
          "type": "integer",
          "description": "Numeric value (seconds to seek)"
        }
      },
      "required": ["command"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | media |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

## Phone Group

### 17. phone_manager

```json
{
  "type": "function",
  "function": {
    "name": "phone_manager",
    "description": "Manage phone calls. Call flow requires user confirmation. NEVER say 'calling' directly.",
    "parameters": {
      "type": "object",
      "properties": {
        "intent": {
          "type": "string",
          "enum": ["call", "search", "history", "complaint", "confirm_call", "cancel_call"]
        },
        "target": {
          "type": "string",
          "description": "Contact name/number or complaint content"
        },
        "history_filter": {
          "type": "string",
          "enum": ["all", "missed", "incoming", "outgoing"]
        }
      },
      "required": ["intent"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | phone |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

## Navigation Group

### 21. search_places

```json
{
  "type": "function",
  "function": {
    "name": "search_places",
    "description": "Search places/POIs by name, category, near a location, or along an active route_id from compute_routes.",
    "parameters": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string",
          "description": "Search query (place name or keyword)"
        },
        "category": {
          "type": "string",
          "enum": ["gas_station", "charging_station", "restaurant", "parking", "hospital", "hotel", "atm", "pharmacy", "cafe"]
        },
        "lat": { "type": "number", "description": "Search center latitude" },
        "lng": { "type": "number", "description": "Search center longitude" },
        "radius": { "type": "number", "description": "Search radius in meters" },
        "max_results": { "type": "integer", "description": "Max results to return (default 5)" },
        "location_query": { "type": "string", "description": "Location name to search near" },
        "route_id": { "type": "string", "description": "Active route ID (from compute_routes). Use for along-route or offset-based search." },
        "time_offset": { "type": "integer", "description": "Search near this point in minutes from departure along the route. Requires route_id." },
        "distance_offset_km": { "type": "number", "description": "Search near this point in km from departure along the route. Requires route_id." },
        "open_now": { "type": "boolean", "description": "Filter to places currently open" }
      },
      "required": ["query"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | navigation |
| mandatory | false |
| enabled | true |
| timeout_ms | 10000 |
| plugin_url | http://vivi-tools-device:80 |

---

### 22. compute_routes

```json
{
  "type": "function",
  "function": {
    "name": "compute_routes",
    "description": "Compute route between coordinates. Actions: calculate (preview route), alternatives (compare routes), route_info (distance/time). All actions require dest_lat+dest_lng (no text destination). For intermediate POIs, use search_places first, then pass selected places as via_waypoints.",
    "parameters": {
      "type": "object",
      "properties": {
        "action": {
          "type": "string",
          "enum": ["calculate", "alternatives", "route_info"],
          "description": "Route computation mode"
        },
        "dest_lat": { "type": "number", "description": "Destination latitude" },
        "dest_lng": { "type": "number", "description": "Destination longitude" },
        "dest_name": { "type": "string", "description": "Display name for destination" },
        "origin_lat": { "type": "number", "description": "Origin latitude override" },
        "origin_lng": { "type": "number", "description": "Origin longitude override" },
        "via_waypoints": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "lat": { "type": "number" },
              "lng": { "type": "number" },
              "name": { "type": "string" },
              "stop_duration_min": { "type": "integer" }
            }
          },
          "description": "Intermediate waypoints (calculate action)"
        },
        "avoid": {
          "type": "string",
          "description": "Comma-separated avoid list: tollRoad, highway, ferry, tunnel"
        },
        "routing_mode": {
          "type": "string",
          "enum": ["fast", "short", "eco"],
          "description": "Route optimization mode"
        },
        "num_alternatives": {
          "type": "integer",
          "description": "Number of alternative routes (alternatives action, default 3)"
        }
      },
      "required": ["dest_lat", "dest_lng"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | navigation |
| mandatory | false |
| enabled | true |
| timeout_ms | 20000 |
| plugin_url | http://vivi-tools-device:80 |

---

### 23. map_control

```json
{
  "type": "function",
  "function": {
    "name": "map_control",
    "description": "Control map display and navigation mode. Display: set_view (2D/3D), set_theme (default/satellite), orientation (north_up/heading_up). Navigation: start_navigation (enter turn-by-turn mode — route already sent by compute_routes), stop_navigation (exit navigation mode). Does NOT compute routes or check traffic — use compute_routes and check_traffic for those.",
    "parameters": {
      "type": "object",
      "properties": {
        "action": {
          "type": "string",
          "enum": ["set_view", "set_theme", "orientation", "start_navigation", "stop_navigation"],
          "description": "Action to perform"
        },
        "view": { "type": "string", "enum": ["2d", "3d"], "description": "Map view mode (set_view)" },
        "theme": { "type": "string", "enum": ["default", "satellite"], "description": "Map theme (set_theme)" },
        "orientation": {
          "type": "string",
          "enum": ["north_up", "heading_up"],
          "description": "Map orientation (orientation)"
        }
      },
      "required": ["action"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | navigation |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

### 24. saved_places

```json
{
  "type": "function",
  "function": {
    "name": "saved_places",
    "description": "Save and list user's favorite places (home, work, custom favorites).",
    "parameters": {
      "type": "object",
      "properties": {
        "action": {
          "type": "string",
          "enum": ["save", "list"],
          "description": "Action: save a new place or list saved places"
        },
        "label": { "type": "string", "description": "Place label (home, work, or custom name)" },
        "lat": { "type": "number", "description": "Place latitude" },
        "lng": { "type": "number", "description": "Place longitude" },
        "address": { "type": "string", "description": "Place address" },
        "title": { "type": "string", "description": "Display title for the place" }
      },
      "required": ["action"]
    }
  }
}
```

| Field | Value |
|---|---|
| group | navigation |
| mandatory | false |
| enabled | true |
| timeout_ms | 5000 |
| plugin_url | http://vivi-tools-device:80 |

---

### 25. check_traffic

```json
{
  "type": "function",
  "function": {
    "name": "check_traffic",
    "description": "Check real-time traffic at a location. Returns congestion level (none/light/moderate/heavy/blocked), jam factor (0-10), average speed, and active incidents (accidents, construction, closures).\nProvide location_query (text) or lat+lng. Also shows traffic overlay on map.",
    "parameters": {
      "type": "object",
      "properties": {
        "location_query": {
          "type": "string",
          "description": "Location/road name to check traffic"
        },
        "lat": { "type": "number", "description": "Latitude of location to check" },
        "lng": { "type": "number", "description": "Longitude of location to check" },
        "radius": { "type": "integer", "description": "Search radius in meters (default 2000)" }
      }
    }
  }
}
```

| Field | Value |
|---|---|
| group | navigation |
| mandatory | false |
| enabled | true |
| timeout_ms | 12000 |
| plugin_url | http://vivi-tools-device:80 |

---

## Notes

- **Source of truth:** `ViviDB2.brain_tools` (25 tools, granular per-category)
- **Gateway cache:** `vivi_gateway.tools` (17 tools — 9 vehicle tools consolidated into `vehicle_control`)
- **Milvus:** Not used in this project
- `web_search` is the only `mandatory=true` tool beside `vehicle_control` in gateway
