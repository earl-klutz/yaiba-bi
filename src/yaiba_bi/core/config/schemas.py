"""データスキーマ定義モジュール

YAIBAから取り込んだ生データと、後工程へ渡す中間データの列構成と型を定義する

## スキーマ定数

Attributes:
    LAYOUT_YAIBA (dict): 生データのスキーマ
    LAYOUT_INTERMEDIATE (dict): 中間データのスキーマ

## 生データ: 座標 (LAYOUT_YAIBA / position)

Attributes:
    timestamp (float): ログ記録時刻(ローカル時刻をUTCとみなしたエポック秒)
    player_id (int): プレイヤーID
    pseudo_user_name (str): 匿名化後ユーザー名
    location_x (float): X座標[m]
    location_y (float): Y座標(高さ)[m]
    location_z (float): Z座標[m]
    rotation_1 (float): X軸まわりの視点角度(ピッチ)[度]
    rotation_2 (float): Y軸まわりの視点角度(ヨー)[度]
    rotation_3 (float): Z軸まわりの視点角度(ロール)[度]
    velocity_x (float): X方向の位置変化[m]
    velocity_y (float): Y方向の位置変化[m]
    velocity_z (float): Z方向の位置変化[m]
    is_vr (bool): VRフラグ(True: VR, False: デスクトップ)
    type_id (str): レコード種別("yaiba/player_position")

## 生データ: 入退室 (LAYOUT_YAIBA / attendance)

Attributes:
    timestamp (float): 入退室時刻(ローカル時刻をUTCとみなしたエポック秒)
    pseudo_user_name (str): 匿名化後ユーザー名
    type_id (str): レコード種別("vrc/player_join" / "vrc/player_left")

## 中間データ: 座標 (LAYOUT_INTERMEDIATE / position)

location_x ～ is_vr は生データと同じ

Attributes:
    second (datetime): ログ記録時刻(ローカル時刻, タイムゾーン情報なし)
    user_id (int): ユーザー識別ID(生データのplayer_id)
    user_name (str): 匿名化後ユーザー名(生データのpseudo_user_name)
    event_day (date): イベント日付(secondの日付部分)
    is_error (bool): レコードエラーフラグ(True: 生データの型と不一致)

## 中間データ: 入退室 (LAYOUT_INTERMEDIATE / attendance)

Attributes:
    second (datetime): 入退室時刻(ローカル時刻, タイムゾーン情報なし)
    action (str): 入退室の種別("join" / "left")
    user_name (str): 匿名化後ユーザー名(生データのpseudo_user_name)
    is_error (bool): レコードエラーフラグ(True: 生データの型と不一致)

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