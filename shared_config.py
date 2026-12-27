# ========== shared_config.py ==========
import os
import json

# 目录配置
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = os.path.join(ROOT_DIR, "我的世界")
SAVES_DIR = os.path.join(GAME_DIR, "saves")
TERRAIN_DIR = os.path.join(GAME_DIR, "terrain")
MUSIC_DIR = os.path.join(GAME_DIR, "music")

# 默认设置
DEFAULT_SETTINGS = {
    "render_distance_horizontal": 24,
    "render_distance_vertical": 12,
    "view_angle": 80,
    "max_fps": 180,
    "world_size": 14,
    "world_layers": 4,
    "vsync": False,
    "fullscreen": False,
    "renderer": "opengl",
    "terrain_type": "perlin",
    "music_enabled": True,
    "seed": None
}

def load_shared_settings():
    """加载共享设置"""
    settings_file = os.path.join(ROOT_DIR, "launcher_settings.json")
    settings = DEFAULT_SETTINGS.copy()
    
    try:
        if os.path.exists(settings_file):
            with open(settings_file, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                for key, value in loaded.items():
                    if key in settings:
                        settings[key] = value
    except Exception as e:
        print(f"加载设置失败: {e}")
    
    return settings

def save_shared_settings(settings):
    """保存共享设置"""
    settings_file = os.path.join(ROOT_DIR, "launcher_settings.json")
    try:
        # 只保存允许的键
        allowed_keys = DEFAULT_SETTINGS.keys()
        save_data = {k: v for k, v in settings.items() if k in allowed_keys}
        with open(settings_file, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"保存设置失败: {e}")
        return False

def get_world_info(world_path):
    """获取世界信息（包括玩家位置和种子）"""
    try:
        import pickle
        if not os.path.exists(world_path):
            return None
        
        with open(world_path, 'rb') as f:
            data = pickle.load(f)
        
        info = {
            'blocks': 0,
            'player_x': 0,
            'player_y': 10,
            'player_z': 0,
            'seed': None,
            'world_size': 14,
            'world_layers': 4
        }
        
        if isinstance(data, dict):
            info['blocks'] = len(data.get('blocks', []))
            info['player_x'] = data.get('player_x', 0)
            info['player_y'] = data.get('player_y', 10)
            info['player_z'] = data.get('player_z', 0)
            info['seed'] = data.get('seed', None)
            info['world_size'] = data.get('world_size', 14)
            info['world_layers'] = data.get('world_layers', 4)
        elif isinstance(data, list):
            info['blocks'] = len(data)
        
        return info
    except Exception as e:
        print(f"读取世界信息失败: {e}")
        return None