"""データスキーマ定義モジュール

## スキーマ定数

Attributes:
    LAYOUT_YAIBA (dict): 生データのスキーマ
    LAYOUT_INTERMEDIATE (dict): 中間データのスキーマ

生データのスキーマはYAIBA由来。中間データのスキーマは後工程へ渡す。
各スキーマの持つAttributeと辞書キーはcolumns.pyを参照のこと。

"""


from datetime import date, datetime

from .columns import (
    # 列名定数
    COL_SECOND,
    COL_USER_ID,
    COL_USER_NAME,
    COL_EVENT_DAY,
    COL_LOCATION_X,
    COL_LOCATION_Y,
    COL_LOCATION_Z,
    COL_ROTATION_1,
    COL_ROTATION_2,
    COL_ROTATION_3,
    COL_ACTION,
    COL_IS_ERROR,
    COL_IS_VR,
    COL_TYPE_ID,
    COL_TIMESTAMP,
    COL_PLAYER_ID,
    COL_PSEUDO_USER_NAME,
    COL_VELOCITY_X,
    COL_VELOCITY_Y,
    COL_VELOCITY_Z,
    # 構造キー定数
    SCHEMA_KEY_POSITION,
    SCHEMA_KEY_ATTENDANCE,
    SCHEMA_KEY_KEYS,
    SCHEMA_KEY_TYPES,
)


# ================================
# Helpers
# ================================

# YAIBAログ由来の識別子。config/ 側に対応する定数がまだ無いため暫定でここに置く。
LOG_ENTRIES_KEY = "log_entries"
TYPE_ID_PLAYER_POSITION = "yaiba/player_position"
TYPE_ID_PLAYER_JOIN = "vrc/player_join"
TYPE_ID_PLAYER_LEFT = "vrc/player_left"
ACTION_JOIN = "join"
ACTION_LEFT = "left"
ACTION_UNKNOWN = "unknown"


###################################
########## 生データスキーマ ##########
###################################


LAYOUT_YAIBA: dict = {
    SCHEMA_KEY_POSITION: {
        SCHEMA_KEY_KEYS: [
            COL_TIMESTAMP, COL_PLAYER_ID, COL_PSEUDO_USER_NAME,
            COL_LOCATION_X, COL_LOCATION_Y, COL_LOCATION_Z,
            COL_ROTATION_1, COL_ROTATION_2, COL_ROTATION_3,
            COL_VELOCITY_X, COL_VELOCITY_Y, COL_VELOCITY_Z,
            COL_IS_VR, COL_TYPE_ID,
        ],
        SCHEMA_KEY_TYPES: [
            float, int, str,
            float, float, float,
            float, float, float,
            float, float, float,
            bool, str,
        ],
    },
    SCHEMA_KEY_ATTENDANCE: {
        SCHEMA_KEY_KEYS: [
            COL_TIMESTAMP, COL_PSEUDO_USER_NAME, COL_TYPE_ID,
        ],
        SCHEMA_KEY_TYPES: [
            float, str, str,
        ],
    },
}

###################################
########## 中間データスキーマ ##########
###################################


LAYOUT_INTERMEDIATE: dict = {
    SCHEMA_KEY_POSITION: {
        SCHEMA_KEY_KEYS: [
            COL_SECOND, COL_USER_ID, COL_USER_NAME,
            COL_LOCATION_X, COL_LOCATION_Y, COL_LOCATION_Z,
            COL_ROTATION_1, COL_ROTATION_2, COL_ROTATION_3,
            COL_VELOCITY_X, COL_VELOCITY_Y, COL_VELOCITY_Z,
            COL_IS_VR, COL_EVENT_DAY, COL_IS_ERROR,
        ],
        SCHEMA_KEY_TYPES: [
            datetime, int, str,
            float, float, float,
            float, float, float,
            float, float, float,
            bool, date, bool,
        ],
    },
    SCHEMA_KEY_ATTENDANCE: {
        SCHEMA_KEY_KEYS: [
            COL_SECOND, COL_ACTION, COL_USER_NAME, COL_IS_ERROR,
        ],
        SCHEMA_KEY_TYPES: [
            datetime, str, str,
            bool,
        ],
    },
}