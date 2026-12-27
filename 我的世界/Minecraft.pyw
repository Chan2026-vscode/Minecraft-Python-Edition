import subprocess
import sys
import os

def install_package(package):
    """自动安装Python包"""
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", package],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return True
    except:
        return False

# 检查并安装必要的库
required_packages = ['ursina', 'pillow', 'perlin-noise']
for package in required_packages:
    try:
        import_name = package.replace('-', '_')
        __import__(import_name)
        print(f"✓ {package} 已安装")
    except ImportError:
        print(f"正在安装 {package}...")
        if install_package(package):
            print(f"✓ {package} 安装成功")
        else:
            print(f"✗ {package} 安装失败，请手动安装: pip install {package}")

# ========== 主程序 ==========
try:
    import threading
    from ursina.prefabs.first_person_controller import FirstPersonController
    from ursina import *
    import tkinter as tk
    import pickle
    import os
    import time
    from collections import defaultdict
    import platform
    import sys
    import random as r
    import wave
    import json
    import math
    from perlin_noise import PerlinNoise

    # 设置工作目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    # ========== 加载配置文件（完整版 - 读取所有启动器设置） ==========
    def load_settings():
        # 尝试多个可能的设置文件位置
        possible_paths = [
            os.path.join(script_dir, "launcher_settings.json"),
            os.path.join(os.path.dirname(script_dir), "launcher_settings.json"),
            os.path.join(os.path.dirname(os.path.dirname(script_dir)), "launcher_settings.json")
        ]
        
        default_settings = {
            "render_distance_horizontal": 24,
            "render_distance_vertical": 12,
            "view_angle": 80,
            "max_fps": 60,
            "world_size": 14,
            "world_layers": 4,
            "vsync": False,
            "fullscreen": False,
            "renderer": "auto",
            "terrain_type": "perlin",
            "music_enabled": True,
            "seed": None
        }
        
        for settings_file in possible_paths:
            try:
                if os.path.exists(settings_file):
                    with open(settings_file, 'r', encoding='utf-8') as f:
                        loaded = json.load(f)
                        for key, value in default_settings.items():
                            if key in loaded:
                                default_settings[key] = loaded[key]
                        print(f"✓ 从 {settings_file} 加载设置")
                        print(f"  渲染器: {default_settings.get('renderer', 'auto')}")
                        print(f"  全屏: {default_settings.get('fullscreen', False)}")
                        print(f"  FPS限制: {default_settings.get('max_fps', 60)}")
                        print(f"  视野角度: {default_settings.get('view_angle', 80)}°")
                        print(f"  渲染距离: {default_settings.get('render_distance_horizontal', 24)}")
                        print(f"  世界大小: {default_settings.get('world_size', 14)}")
                        print(f"  地下层数: {default_settings.get('world_layers', 4)}")
                        print(f"  地形类型: {default_settings.get('terrain_type', 'perlin')}")
                        print(f"  种子: {default_settings.get('seed', '随机')}")
                        return default_settings
            except Exception as e:
                print(f"加载设置失败 ({settings_file}): {e}")
        
        print("使用默认设置")
        return default_settings

    settings = load_settings()

    # ========== 读取所有设置 ==========
    RENDER_DISTANCE_HORIZONTAL = settings.get("render_distance_horizontal", 24)
    RENDER_DISTANCE_VERTICAL = settings.get("render_distance_vertical", 12)
    VIEW_ANGLE = settings.get("view_angle", 80)
    MAX_FPS = settings.get("max_fps", 60)
    WORLD_SIZE = settings.get("world_size", 14)
    WORLD_LAYERS = settings.get("world_layers", 4)
    FULLSCREEN = settings.get("fullscreen", False)
    RENDERER = settings.get("renderer", "auto")
    TERRAIN_TYPE = settings.get("terrain_type", "perlin")
    MUSIC_ENABLED = settings.get("music_enabled", True)
    WORLD_SEED = settings.get("seed", None)

    print(f"✅ 加载设置完成:")
    print(f"  渲染器: {RENDERER}")
    print(f"  全屏: {FULLSCREEN}")
    print(f"  FPS限制: {MAX_FPS}")
    print(f"  视野角度: {VIEW_ANGLE}°")
    print(f"  世界大小: {WORLD_SIZE}")
    print(f"  地下层数: {WORLD_LAYERS}")
    print(f"  地形类型: {TERRAIN_TYPE}")
    print(f"  种子: {WORLD_SEED if WORLD_SEED else '随机'}")

    # ========== 获取命令行参数 ==========
    selected_world = None
    if len(sys.argv) > 1:
        selected_world = sys.argv[1]
        print(f"从启动器启动，世界: {selected_world}")

    # ========== 柏林噪声地形生成器 ==========
    # 噪声对象缓存：PerlinNoise 构造开销大，按 (octaves, seed) 复用，避免每次调用都新建
    _noise_cache = {}

    def _get_noise(octaves, seed):
        key = (octaves, seed)
        n = _noise_cache.get(key)
        if n is None:
            n = PerlinNoise(octaves=octaves, seed=seed)
            _noise_cache[key] = n
        return n

    def get_height(x, z, scale=0.03, octaves=5, persistence=0.6, lacunarity=2.2, seed=None):
        if seed is None:
            seed = r.randint(-999999999, 999999999)
        noise = _get_noise(octaves, seed)
        height = noise([x * scale, z * scale]) * 1.2
        
        noise2 = _get_noise(6, seed + 1)
        detail = noise2([x * scale * 2.5, z * scale * 2.5]) * 0.5
        height += detail * 0.3
        
        noise3 = _get_noise(3, seed + 2)
        large_feature = noise3([x * scale * 0.5, z * scale * 0.5]) * 0.8
        height += large_feature * 0.5
        
        if height > 0.8:
            height += (height - 0.8) * 0.8
        elif height < -0.6:
            height -= (abs(height) - 0.6) * 0.5
        
        return height

    def is_water_area(x, z):
        noise_water = _get_noise(3, 100)
        water_value = noise_water([x * 0.05, z * 0.05])
        return water_value > 0.45

    def generate_world_with_heightmap(world_radius, layers):
        print(f"生成柏林噪声地形... 半径: {world_radius}, 层数: {layers}")
        
        # 使用种子
        seed = WORLD_SEED if WORLD_SEED is not None else r.randint(-999999999, 999999999)
        print(f"使用种子: {seed}")
        
        blocks = []
        
        height_map = {}
        min_height = float('inf')
        max_height = -float('inf')
        
        print("计算高度图...")
        total_positions = (world_radius * 2 + 1) ** 2
        count = 0
        for z in range(-world_radius, world_radius + 1):
            for x in range(-world_radius, world_radius + 1):
                height = get_height(x, z, seed=seed)
                terrain_height = int((height + 1) * (layers - 0.5)) + 1
                terrain_height = max(1, min(layers + 2, terrain_height))
                height_map[(x, z)] = terrain_height
                if terrain_height < min_height:
                    min_height = terrain_height
                if terrain_height > max_height:
                    max_height = terrain_height
                
                count += 1
                if count % 100 == 0:
                    print(f"  进度: {count}/{total_positions}")
        
        print(f"高度范围: {min_height} ~ {max_height}")
        
        print("生成地形方块...")
        water_count = 0
        for z in range(-world_radius, world_radius + 1):
            for x in range(-world_radius, world_radius + 1):
                terrain_height = height_map[(x, z)]
                is_water = (terrain_height <= 3 and is_water_area(x, z))
                
                for y in range(-1, terrain_height):
                    if y == terrain_height - 1:
                        if is_water:
                            texture = 'stone'
                            water_count += 1
                        else:
                            texture = 'grass'
                    elif y > terrain_height - 4:
                        if is_water and y >= terrain_height - 2:
                            texture = 'water'
                            water_count += 1
                        else:
                            texture = 'stone'
                    else:
                        texture = 'stone'
                    
                    block = Block(position=(x, y, z), texture=texture)
                    blocks.append(block)
                
                if terrain_height >= 5 and not is_water and r.random() < 0.012:
                    if abs(x) > 3 and abs(z) > 3:
                        tree_height = r.randint(3, 6)
                        for h in range(tree_height):
                            block = Block(position=(x, terrain_height + h, z), texture='wood')
                            blocks.append(block)
                        for dx in range(-2, 3):
                            for dz in range(-2, 3):
                                for dy in range(-1, 2):
                                    if abs(dx) == 2 and abs(dz) == 2:
                                        continue
                                    if abs(dx) == 2 or abs(dz) == 2:
                                        if dy == 0:
                                            block = Block(position=(x + dx, terrain_height + tree_height - 1 + dy, z + dz), texture='leaf')
                                            blocks.append(block)
                                    else:
                                        block = Block(position=(x + dx, terrain_height + tree_height - 1 + dy, z + dz), texture='leaf')
                                        blocks.append(block)
        
        print(f"地形生成完成！共 {len(blocks)} 个方块（其中水坑方块: {water_count}）")
        return blocks

    # ========== 渲染器性能等级 ==========
    RENDERER_PERFORMANCE = {
        'vulkan': 5,
        'metal': 5,
        'dx12': 4,
        'dx11': 3,
        'opengl': 2,
        'dx9': 1,
        'fallback': 1,
    }
    
    def get_render_config(perf_level):
        configs = {
            5: {"horizontal": 64, "vertical": 32, "view_angle": 100, "desc": "Vulkan/Metal (最佳性能)"},
            4: {"horizontal": 48, "vertical": 24, "view_angle": 90, "desc": "DirectX 12 (高性能)"},
            3: {"horizontal": 32, "vertical": 16, "view_angle": 80, "desc": "DirectX 11 (良好性能)"},
            2: {"horizontal": 20, "vertical": 10, "view_angle": 70, "desc": "OpenGL (中等性能)"},
            1: {"horizontal": 12, "vertical": 6,  "view_angle": 60, "desc": "兼容模式 (基础性能)"},
            0: {"horizontal": 16, "vertical": 8,  "view_angle": 65, "desc": "未知渲染器"},
        }
        return configs.get(perf_level, configs[0])

    # ========== 初始化Ursina ==========
    system = platform.system()
    app = None

    def get_renderers_to_try():
        if RENDERER != "auto":
            perf = RENDERER_PERFORMANCE.get(RENDERER, 3)
            return [(RENDERER, RENDERER, perf)]
        
        if system == 'Windows':
            return [
                ('dx11', 'DirectX 11', 3),
                ('opengl', 'OpenGL', 2),
                (None, '自动', 1)
            ]
        elif system == 'Linux':
            return [('opengl', 'OpenGL', 2), (None, '自动', 1)]
        elif system == 'Darwin':
            return [('opengl', 'OpenGL', 2), (None, '自动', 1)]
        else:
            return [(None, '自动', 1)]

    used_renderer = None
    performance_level = 1

    for r_name, r_desc, r_perf in get_renderers_to_try():
        try:
            print(f"尝试渲染器: {r_desc} (性能等级: {r_perf})")
            if r_name is None:
                app = Ursina(
                    title='Minecraft', 
                    borderless=False, 
                    fullscreen=FULLSCREEN,
                    vsync=settings.get("vsync", False)
                )
            else:
                app = Ursina(
                    title='Minecraft', 
                    renderer=r_name, 
                    borderless=False, 
                    fullscreen=FULLSCREEN,
                    vsync=settings.get("vsync", False)
                )
            used_renderer = r_name if r_name else "auto"
            performance_level = r_perf
            print(f"✓ 成功! 使用: {r_desc}")
            break
        except Exception as e:
            print(f"✗ {r_desc} 失败: {str(e)[:80]}")
            continue

    if app is None:
        try:
            print("使用最后备用方案...")
            app = Ursina(title='Minecraft', borderless=False, fullscreen=FULLSCREEN)
            used_renderer = "fallback"
            performance_level = 1
        except Exception as e:
            print(f"无法启动: {e}")
            sys.exit(1)

    # ========== 应用FPS限制 ==========
    if MAX_FPS > 0:
        application.max_fps = MAX_FPS
        print(f"FPS限制: {MAX_FPS}")
    else:
        application.max_fps = 9999
        print("FPS: 无限制")

    # ========== 应用视野角度 ==========
    if VIEW_ANGLE > 0:
        camera.fov = VIEW_ANGLE
        print(f"视野角度: {VIEW_ANGLE}°")

    # ========== 根据性能等级强制设置渲染距离 ==========
    render_config = get_render_config(performance_level)

    # 使用设置中的值覆盖
    if RENDER_DISTANCE_HORIZONTAL > render_config['horizontal']:
        render_config['horizontal'] = RENDER_DISTANCE_HORIZONTAL
    if RENDER_DISTANCE_VERTICAL > render_config['vertical']:
        render_config['vertical'] = RENDER_DISTANCE_VERTICAL
    if VIEW_ANGLE > render_config['view_angle']:
        render_config['view_angle'] = VIEW_ANGLE

    RENDER_DISTANCE_HORIZONTAL = render_config['horizontal']
    RENDER_DISTANCE_VERTICAL = render_config['vertical']
    VIEW_ANGLE = render_config['view_angle']

    print("=" * 50)
    print(f"渲染器: {used_renderer}")
    print(f"性能等级: {performance_level}/5 - {render_config['desc']}")
    print(f"地形类型: {TERRAIN_TYPE}")
    print(f"世界大小: {WORLD_SIZE}, 地下层数: {WORLD_LAYERS}")
    print(f"渲染距离: 水平{RENDER_DISTANCE_HORIZONTAL} 垂直{RENDER_DISTANCE_VERTICAL}")
    print(f"视野角度: {VIEW_ANGLE}°")
    print(f"种子: {WORLD_SEED if WORLD_SEED else '随机'}")
    print("=" * 50)

    # ========== 创建必要目录 ==========
    for dir_name in ['terrain', 'music', 'saves']:
        dir_path = os.path.join(script_dir, dir_name)
        if not os.path.exists(dir_path):
            os.makedirs(dir_path)

    # ========== 加载纹理和图标 ==========
    def load_texture_safe(path, default='cube'):
        full_path = os.path.join(script_dir, path)
        if os.path.exists(full_path):
            try:
                return load_texture(path)
            except:
                return load_texture(default)
        return load_texture(default)

    grass_texture = load_texture_safe('terrain/grass_block.jpg')
    stone_texture = load_texture_safe('terrain/stone_block.jpg')
    brick_texture = load_texture_safe('terrain/bricks.jpg')
    gold_texture = load_texture_safe('terrain/org1.jpg')
    water_texture = load_texture_safe('terrain/org1.jpg')

    # 加载左上角图标
    icon_texture = None
    icon_entity = None
    
    try:
        icon_path = os.path.join(script_dir, "terrain", "minecraftIcon.ico")
        if os.path.exists(icon_path):
            icon_texture = load_texture(icon_path)
            print("✅ 左上角图标已加载")
        else:
            print("⚠️ 图标文件不存在: terrain/minecraftIcon.ico")
    except Exception as e:
        print(f"⚠️ 加载图标失败: {e}")

    # ========== 增强光照系统 ==========
    try:
        from panda3d.core import DirectionalLight as PandaDirectionalLight
        from panda3d.core import AmbientLight as PandaAmbientLight
        
        # 场景雾效
        scene.fog_color = color.rgb(100, 150, 200)
        scene.fog_density = 0.0005
        
        render = application.base.render
        
        # 主方向光（带阴影）
        dlight = PandaDirectionalLight("sun")
        dlight.setColor((1.0, 0.95, 0.85, 1.0))
        dlight.setShadowCaster(True, 2048, 2048)
        dlight.getLens().setFilmSize(60, 60)
        dlight.getLens().setNearFar(1, 200)
        dlight.setShadowOffset(0.001)
        dlight.setShadowBias(0.001)
        
        dlnp = render.attachNewNode(dlight)
        dlnp.setPos(30, -50, 60)
        dlnp.lookAt(0, 0, 0)
        render.setLight(dlnp)
        
        # 环境光
        alight = PandaAmbientLight("ambient")
        alight.setColor((0.35, 0.4, 0.5, 1.0))
        alnp = render.attachNewNode(alight)
        render.setLight(alnp)
        
        # 填充光（减少全黑阴影）
        fill_light = PandaDirectionalLight("fill")
        fill_light.setColor((0.15, 0.15, 0.2, 1.0))
        fill_light.setShadowCaster(False)
        flnp = render.attachNewNode(fill_light)
        flnp.setPos(-30, 40, 20)
        flnp.lookAt(0, 0, 0)
        render.setLight(flnp)
        
        sun_node = dlnp
        sun_light_obj = dlight
        ambient_light_obj = alight
        fill_light_node = flnp
        
        print("✅ Panda3D光照系统已启用 (方向光 + 阴影 2048x2048 + 填充光)")
    except Exception as e:
        print(f"⚠️ 光照初始化失败: {e}")
        sun_node = None
        sun_light_obj = None
        ambient_light_obj = None
        fill_light_node = None

    # ========== 游戏设置 ==========
    window.exit_button.visible = False
    window.fullscreen = FULLSCREEN
    window.borderless = False
    window.fps_counter.enabled = True
    
    # 设置窗口图标
    try:
        icon_path = os.path.join(script_dir, "terrain", "minecraftIcon.ico")
        if os.path.exists(icon_path):
            window.icon = load_texture(icon_path)
            print("✅ 窗口图标已设置")
        else:
            print("⚠️ 窗口图标文件不存在")
    except Exception as e:
        print(f"⚠️ 设置窗口图标失败: {e}")
    
    mouse.locked = True
    mouse.visible = False
    window.hide_cursor = True
    
    block_pick = 1

    saves_dir = os.path.join(script_dir, "saves")
    if selected_world:
        SAVE_FILE = os.path.join(saves_dir, f"{selected_world}.pkl")
    else:
        pkl_files = [f for f in os.listdir(saves_dir) if f.endswith('.pkl')] if os.path.exists(saves_dir) else []
        if pkl_files:
            pkl_files.sort(key=lambda x: os.path.getmtime(os.path.join(saves_dir, x)), reverse=True)
            SAVE_FILE = os.path.join(saves_dir, pkl_files[0])
        else:
            SAVE_FILE = os.path.join(saves_dir, "New World.pkl")
    
    PLACE_DISTANCE = 8

    # ========== 音乐系统 ==========
    music_thread = None
    stop_music = False
    current_music = None
    music_started = False

    def play_wav_music_loop():
        global stop_music, current_music
        
        music_dir = os.path.join(script_dir, "music")
        if not os.path.exists(music_dir):
            return
        
        music_files = [f for f in os.listdir(music_dir) if f.endswith('.wav')]
        if not music_files:
            return
        
        if "C418.wav" in music_files:
            music_files.remove("C418.wav")
            music_files.insert(0, "C418.wav")
        
        while not stop_music:
            try:
                if len(music_files) > 0:
                    current_music = music_files[0]
                    music_files.append(music_files.pop(0))
                
                music_path = os.path.join(music_dir, current_music)
                
                if system == 'Windows':
                    import winsound
                    try:
                        with wave.open(music_path, 'rb') as wav:
                            duration = wav.getnframes() / float(wav.getframerate())
                    except:
                        duration = 180
                    winsound.PlaySound(music_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                    start_time = time.time()
                    while not stop_music and time.time() - start_time < duration:
                        time.sleep(0.5)
                    if not stop_music:
                        winsound.PlaySound(None, winsound.SND_PURGE)
                else:
                    try:
                        import pygame
                        pygame.mixer.init()
                        pygame.mixer.music.load(music_path)
                        pygame.mixer.music.play()
                        while pygame.mixer.music.get_busy() and not stop_music:
                            time.sleep(0.5)
                        pygame.mixer.music.stop()
                    except ImportError:
                        break
            except:
                time.sleep(1)

    def start_background_music():
        global music_thread, stop_music, music_started
        if not MUSIC_ENABLED:
            return
        if music_started:
            return
        music_started = True
        stop_music = False
        music_dir = os.path.join(script_dir, "music")
        if not os.path.exists(music_dir):
            return
        music_files = [f for f in os.listdir(music_dir) if f.endswith('.wav')]
        if not music_files:
            return
        music_thread = threading.Thread(target=play_wav_music_loop, daemon=True)
        music_thread.start()

    # ========== FPS计数器 ==========
    class FPSCounter:
        def __init__(self):
            self.frame_count = 0
            self.current_fps = 60
            self.update_interval = 0.5
            self.last_update = time.time()
        
        def update(self):
            self.frame_count += 1
            current_time = time.time()
            if current_time - self.last_update >= self.update_interval:
                elapsed = current_time - self.last_update
                if elapsed > 0:
                    self.current_fps = self.frame_count / elapsed
                self.frame_count = 0
                self.last_update = current_time
                window.title = f"Minecraft | FPS:{int(self.current_fps)} | {used_renderer}"
            return self.current_fps

    fps_counter = FPSCounter()

    # ========== 辅助函数 ==========
    def distance_3d(pos1, pos2):
        dx = pos1.x - pos2.x
        dy = pos1.y - pos2.y
        dz = pos1.z - pos2.z
        return dx*dx + dy*dy + dz*dz

    # ========== 精细碰撞检测系统 ==========
    def is_block_at(x, y, z):
        """检查指定位置是否有方块"""
        key = (int(round(x)), int(round(y)), int(round(z)))
        return key in block_map

    def is_colliding(pos, width=0.3, height=1.6):
        """精细碰撞检测 - 使用多个碰撞点"""
        half_width = width / 2
        
        check_points = [
            (0, 0, 0),
            (half_width, 0, 0),
            (-half_width, 0, 0),
            (0, 0, half_width),
            (0, 0, -half_width),
            (half_width, 0, half_width),
            (-half_width, 0, -half_width),
            (half_width, 0, -half_width),
            (-half_width, 0, half_width),
            (0, height * 0.5, 0),
            (half_width, height * 0.5, 0),
            (-half_width, height * 0.5, 0),
            (0, height * 0.5, half_width),
            (0, height * 0.5, -half_width),
            (0, height - 0.1, 0),
            (half_width * 0.5, height - 0.1, 0),
            (-half_width * 0.5, height - 0.1, 0),
            (0, height - 0.1, half_width * 0.5),
            (0, height - 0.1, -half_width * 0.5),
        ]
        
        for dx, dy, dz in check_points:
            bx = int(round(pos.x + dx))
            by = int(round(pos.y + dy))
            bz = int(round(pos.z + dz))
            key = (bx, by, bz)
            if key in block_map:
                return True
        return False

    # ========== 修复 move_player_smooth 函数 - 防止摔落穿模 ==========
    def move_player_smooth(player, dx, dy, dz, delta):
        """平滑移动玩家 - 精细碰撞处理（防摔落穿模）"""
        new_pos = Vec3(player.position)
        
        # 限制最大下落速度，防止穿模
        max_fall_speed = -15
        if dy < max_fall_speed:
            dy = max_fall_speed
        
        # 细分移动步长，防止高速穿过方块
        steps = 1
        max_step_size = 0.3
        
        total_dist = abs(dx * delta) + abs(dy * delta) + abs(dz * delta)
        if total_dist > max_step_size:
            steps = max(2, int(total_dist / max_step_size) + 1)
        
        if abs(dy * delta) > 0.3:
            steps = max(steps, int(abs(dy * delta) / 0.2) + 1)
        
        # 分步移动
        for step in range(steps):
            step_dx = dx * delta / steps
            step_dy = dy * delta / steps
            step_dz = dz * delta / steps
            
            # X轴移动
            if step_dx != 0:
                test_pos = Vec3(new_pos.x + step_dx, new_pos.y, new_pos.z)
                if not is_colliding(test_pos):
                    new_pos.x = test_pos.x
            
            # Z轴移动
            if step_dz != 0:
                test_pos = Vec3(new_pos.x, new_pos.y, new_pos.z + step_dz)
                if not is_colliding(test_pos):
                    new_pos.z = test_pos.z
            
            # Y轴移动
            if step_dy != 0:
                test_pos = Vec3(new_pos.x, new_pos.y + step_dy, new_pos.z)
                if not is_colliding(test_pos):
                    new_pos.y = test_pos.y
                else:
                    if step_dy < 0:
                        for offset in [0.01, 0.02, 0.05, 0.1]:
                            test_pos = Vec3(new_pos.x, new_pos.y + step_dy + offset, new_pos.z)
                            if not is_colliding(test_pos):
                                new_pos.y = test_pos.y
                                break
        
        # 防卡墙
        if is_colliding(new_pos):
            push_offsets = [(0.1, 0, 0), (-0.1, 0, 0), (0, 0.1, 0), (0, -0.1, 0), (0, 0, 0.1), (0, 0, -0.1)]
            for px, py, pz in push_offsets:
                test_pos = Vec3(new_pos.x + px, new_pos.y + py, new_pos.z + pz)
                if not is_colliding(test_pos):
                    new_pos = test_pos
                    break
        
        player.position = new_pos

    # ========== 遮挡剔除系统 ==========
    def is_block_surrounded(x, y, z):
        if y >= -2:
            return False
        # 直接用 in 判断，避免每次构造 neighbors 列表
        bm = block_map
        if (x+1, y, z) not in bm: return False
        if (x-1, y, z) not in bm: return False
        if (x, y+1, z) not in bm: return False
        if (x, y-1, z) not in bm: return False
        if (x, y, z+1) not in bm: return False
        if (x, y, z-1) not in bm: return False
        return True

    def is_block_occluded_from_player(x, y, z, player_pos):
        px, py, pz = player_pos
        
        dx = (x + 0.5) - px
        dy = (y + 0.5) - py
        dz = (z + 0.5) - pz
        
        distance = math.sqrt(dx*dx + dy*dy + dz*dz)
        if distance < 0.01:
            return False
        
        dx /= distance
        dy /= distance
        dz /= distance
        
        # step 0.3 -> 0.5：遮挡判定不需要高精度，减少步进次数
        step = 0.5
        current_dist = 0.5
        limit = distance - 0.5
        bm = block_map
        
        while current_dist < limit:
            current_dist += step
            if current_dist >= limit:
                break
            
            check_x = round(px + dx * current_dist)
            check_y = round(py + dy * current_dist)
            check_z = round(pz + dz * current_dist)
            
            if check_x == x and check_y == y and check_z == z:
                continue
            
            if (check_x, check_y, check_z) in bm:
                return True
        
        return False

    def is_in_view_frustum(x, y, z, player_pos, player_rotation, forward=None):
        dx = x - player_pos[0]
        dy = y - player_pos[1]
        dz = z - player_pos[2]
        
        distance_sq = dx*dx + dy*dy + dz*dz
        if distance_sq < 0.01:
            return True
        
        distance = math.sqrt(distance_sq)
        dx /= distance
        dy /= distance
        dz /= distance
        
        # forward 由调用方每轮算一次，避免每方块重复 sin/cos
        if forward is None:
            yaw = math.radians(player_rotation[1])
            forward_x = -math.sin(yaw)
            forward_z = -math.cos(yaw)
        else:
            forward_x, forward_z = forward
        
        dot_product = dx * forward_x + dz * forward_z
        
        if dot_product < -0.1 and distance > 2:
            return False
        
        if dot_product > -0.1:
            angle = math.degrees(math.acos(max(-1, min(1, dot_product))))
            if angle <= VIEW_ANGLE * 1.4:
                return True
        
        if distance < 2:
            return True
        
        return False

    def should_render_block(x, y, z, player_pos, player_rotation, forward=None):
        px, py, pz = player_pos
        
        dx = abs(x - px)
        dz = abs(z - pz)
        dy = abs(y - py)
        
        if dx > RENDER_DISTANCE_HORIZONTAL or dz > RENDER_DISTANCE_HORIZONTAL:
            return False
        if dy > RENDER_DISTANCE_VERTICAL:
            return False
        
        if dx < 4 and dz < 4 and dy < 4:
            return True
        
        if is_block_surrounded(x, y, z):
            return False
        
        if not is_in_view_frustum(x, y, z, player_pos, player_rotation, forward):
            return False
        
        if dx > 8 or dz > 8 or dy > 4:
            if is_block_occluded_from_player(x, y, z, player_pos):
                return False
        
        return True

    # ========== Block类 ==========
    block_map = {}
    all_blocks = []

    class Block(Button):
        def __init__(self, position=(0,0,0), texture='grass'):
            if texture == 'grass' or texture == '草':
                tex = grass_texture
                texture_name = 'grass'
            elif texture == 'stone' or texture == '石头':
                tex = stone_texture
                texture_name = 'stone'
            elif texture == 'brick' or texture == '砖':
                tex = brick_texture
                texture_name = 'brick'
            elif texture == 'gold' or texture == '黄金' or texture == 'diamond':
                tex = gold_texture
                texture_name = 'gold'
            elif texture == 'water' or texture == '水':
                tex = water_texture
                texture_name = 'water'
            elif texture == 'wood' or texture == '木头':
                tex = brick_texture
                texture_name = 'brick'
            elif texture == 'leaf' or texture == '树叶':
                tex = grass_texture
                texture_name = 'grass'
            else:
                tex = grass_texture
                texture_name = 'grass'
            
            self.block_x = int(position[0])
            self.block_y = int(position[1])
            self.block_z = int(position[2])
            
            super().__init__(
                parent=scene,
                position=position,
                model='cube',
                origin_y=0.5,
                texture=tex,
                color=color.white,
                scale=1,
                double_sided=False
            )
            self.x = position[0]
            self.y = position[1]
            self.z = position[2]
            self.texture_name = texture_name
            self.enabled = False
            
            block_map[(self.x, self.y, self.z)] = self
            
        def input(self, key):
            if not self.hovered or not self.enabled:
                return
                
            if key == 'left mouse down':
                bx, by, bz = self.block_x, self.block_y, self.block_z
                player_pos = Vec3(
                    player.world_position.x if hasattr(player, 'world_position') else player.x,
                    player.world_position.y if hasattr(player, 'world_position') else player.y,
                    player.world_position.z if hasattr(player, 'world_position') else player.z
                )
                block_pos = Vec3(bx, by, bz)
                
                if distance_3d(player_pos, block_pos) <= PLACE_DISTANCE * PLACE_DISTANCE:
                    key = (bx, by, bz)
                    if key in block_map:
                        del block_map[key]
                    if self in all_blocks:
                        all_blocks.remove(self)
                    destroy(self)
                    
            elif key == 'right mouse down':
                bx, by, bz = self.block_x, self.block_y, self.block_z
                normal = mouse.normal
                if normal is None:
                    return
                
                new_x = bx + round(normal[0])
                new_y = by + round(normal[1])
                new_z = bz + round(normal[2])
                
                player_pos = Vec3(
                    player.world_position.x if hasattr(player, 'world_position') else player.x,
                    player.world_position.y if hasattr(player, 'world_position') else player.y,
                    player.world_position.z if hasattr(player, 'world_position') else player.z
                )
                new_pos = Vec3(new_x, new_y, new_z)
                
                if distance_3d(player_pos, new_pos) > PLACE_DISTANCE * PLACE_DISTANCE:
                    return
                
                pos_key = (new_x, new_y, new_z)
                
                # 检查玩家位置（脚部和头部）
                player_feet_key = (
                    round(player_pos.x),
                    round(player_pos.y),
                    round(player_pos.z)
                )
                player_head_key = (
                    round(player_pos.x),
                    round(player_pos.y + 1.6),
                    round(player_pos.z)
                )
                player_body_key = (
                    round(player_pos.x),
                    round(player_pos.y + 0.8),
                    round(player_pos.z)
                )
                
                if pos_key == player_feet_key or pos_key == player_head_key or pos_key == player_body_key:
                    return
                
                # 检查玩家周围一格
                for dx in [-1, 0, 1]:
                    for dz in [-1, 0, 1]:
                        for dy in [0, 1]:
                            if dx == 0 and dz == 0 and dy == 0:
                                continue
                            check_key = (
                                round(player_pos.x + dx),
                                round(player_pos.y + dy),
                                round(player_pos.z + dz)
                            )
                            if pos_key == check_key:
                                return
                
                if pos_key not in block_map:
                    textures = ['grass', 'stone', 'brick', 'gold']
                    texture = textures[block_pick - 1] if 1 <= block_pick <= 4 else 'grass'
                    block = Block(position=pos_key, texture=texture)
                    all_blocks.append(block)

    # ========== 可见性更新 ==========
    visibility_update_counter = 0
    VISIBILITY_UPDATE_INTERVAL = 3
    visibility_far_phase = [0]
    
    def update_visibility_optimized():
        global visibility_update_counter
        
        visibility_update_counter += 1
        if visibility_update_counter < VISIBILITY_UPDATE_INTERVAL:
            return
        
        visibility_update_counter = 0
        
        if not all_blocks:
            return
        
        if hasattr(player, 'world_position'):
            px, py, pz = player.world_position.x, player.world_position.y, player.world_position.z
        else:
            px, py, pz = player.x, player.y, player.z
        
        player_pos = (px, py, pz)
        player_rotation = (player.rotation_x, player.rotation_y, player.rotation_z)
        
        # 每轮预计算视线朝向，避免每方块重复 sin/cos
        yaw = math.radians(player_rotation[1])
        forward = (-math.sin(yaw), -math.cos(yaw))
        
        total_blocks = len(all_blocks)
        near_sq = 16 * 16   # 近处方块每轮都更新
        far_sq = 32 * 32    # 远处方块降频更新
        
        # 本轮只处理 1/phase 的远处方块，轮流覆盖，降低单帧负载
        far_phase = visibility_far_phase[0]
        visibility_far_phase[0] = (far_phase + 1) % 3
        
        for i in range(total_blocks):
            block = all_blocks[i]
            if not block:
                continue
            
            bdx = block.x - px
            bdy = block.y - py
            bdz = block.z - pz
            dsq = bdx*bdx + bdy*bdy + bdz*bdz
            
            # 远处方块按 i % 3 == far_phase 轮流更新，单帧只处理三分之一
            if dsq > near_sq and dsq <= far_sq:
                pass
            elif dsq > far_sq:
                if (i % 3) != far_phase:
                    continue
            
            should_visible = should_render_block(
                block.x, block.y, block.z,
                player_pos,
                player_rotation,
                forward
            )
            
            if block.enabled != should_visible:
                block.enabled = should_visible
        
        # 动态光照
        if sun_node and sun_light_obj:
            t = time.time() * 0.03
            sun_x = math.sin(t) * 0.7
            sun_y = -abs(math.cos(t)) * 0.7 - 0.15
            sun_z = math.cos(t) * 0.7
            
            sun_node.setPos(sun_x * 120, sun_z * 120, sun_y * 120)
            sun_node.lookAt(0, 0, 0)
            
            sun_height = max(0, -sun_y)
            brightness = 0.2 + sun_height * 0.8
            
            if sun_height > 0.3:
                sun_light_obj.setColor((1.0 * brightness, 0.95 * brightness, 0.85 * brightness, 1.0))
            else:
                sunset_factor = sun_height / 0.3
                sun_light_obj.setColor((1.0 * brightness, 0.5 * brightness + 0.3 * sunset_factor, 0.2 * brightness + 0.3 * sunset_factor, 1.0))
            
            ambient_brightness = 0.15 + sun_height * 0.35
            ambient_light_obj.setColor((0.2 + 0.15 * ambient_brightness, 0.25 + 0.15 * ambient_brightness, 0.4 + 0.15 * ambient_brightness, 1.0))

    # ========== 存档系统 ==========
    def save_world(blocks):
        save_data = []
        for block in blocks:
            if block:
                save_data.append({
                    'x': block.x,
                    'y': block.y,
                    'z': block.z,
                    'type': block.texture_name
                })
        
        try:
            save_dir = os.path.dirname(SAVE_FILE)
            if not os.path.exists(save_dir):
                os.makedirs(save_dir)
            
            with open(SAVE_FILE, 'wb') as f:
                pickle.dump(save_data, f)
            print(f"世界已保存！共 {len(save_data)} 个方块")
        except Exception as e:
            print(f"保存失败: {e}")

    def load_world():
        if not os.path.exists(SAVE_FILE):
            return None
        
        try:
            with open(SAVE_FILE, 'rb') as f:
                save_data = pickle.load(f)
            
            if not save_data:
                return None
            
            blocks = []
            for data in save_data:
                block = Block(position=(data['x'], data['y'], data['z']), texture=data['type'])
                blocks.append(block)
            
            print(f"从存档加载世界！共 {len(blocks)} 个方块")
            return blocks
        except Exception as e:
            print(f"加载存档失败: {e}")
            return None

    def generate_new_world():
        if TERRAIN_TYPE == "perlin":
            return generate_world_with_heightmap(WORLD_SIZE, WORLD_LAYERS)
        else:
            print(f"生成平坦世界... 半径: {WORLD_SIZE}, 层数: {WORLD_LAYERS}")
            blocks = []
            
            world_radius = WORLD_SIZE
            layers = WORLD_LAYERS
            
            for z in range(-world_radius, world_radius + 1):
                for x in range(-world_radius, world_radius + 1):
                    for y in range(-1, -1 - layers, -1):
                        if y == -1:
                            texture = 'grass'
                        else:
                            texture = 'stone'
                        block = Block(position=(x, y, z), texture=texture)
                        blocks.append(block)
            
            print(f"世界生成完成！共 {len(blocks)} 个方块")
            return blocks

    # ========== UI ==========
    def update_fps_display():
        current_fps = fps_counter.update()

    # ========== 初始化世界 ==========
    print("正在加载世界...")
    all_blocks = load_world()
    if all_blocks is None or len(all_blocks) == 0:
        all_blocks = generate_new_world()
        save_world(all_blocks)
    else:
        print(f"存档加载完成！共 {len(all_blocks)} 个方块")

    # ========== 创建玩家 ==========
    player = FirstPersonController()
    player.position = Vec3(0, 10, 0)
    player.speed = 8

    sky = Sky()

    # ========== 显示左上角图标 ==========
    if icon_texture is not None:
        try:
            icon_entity = Entity(
                parent=camera.ui,
                model='quad',
                texture=icon_texture,
                scale=0.06,
                position=(-0.92, 0.46, 0),
                rotation_z=0
            )
            print("✅ 左上角图标已显示")
        except Exception as e:
            print(f"⚠️ 显示图标失败: {e}")
    else:
        try:
            icon_entity = Text(
                text="⛏️",
                position=(-0.93, 0.47),
                scale=1.5,
                color=color.white,
                parent=camera.ui
            )
            print("✅ 左上角文字图标已显示")
        except:
            pass

    current_block_text = Text(
        text="Grass [1]",
        position=(-0.85, -0.48),
        origin=(0, 0),
        scale=1,
        color=color.yellow
    )

    info_text = Text(
        text=f"[{used_renderer}] Lv:{performance_level} | {TERRAIN_TYPE} | 大小:{WORLD_SIZE} 层:{WORLD_LAYERS}",
        position=(-0.85, 0.38),
        scale=0.6,
        color=color.cyan
    )

    # ========== 游戏循环 ==========
    _loop_initialized = [False]

    def update():
        # 只初始化一次：原代码每帧都调用，会反复起音乐线程/建FPS计时器
        if not _loop_initialized[0]:
            _loop_initialized[0] = True
            start_background_music()
            update_fps_display()
        
        if not mouse.locked:
            mouse.locked = True
            mouse.visible = False
        
        update_visibility_optimized()
        
        player_y = player.world_position.y if hasattr(player, 'world_position') else player.y
        if player_y < -15:
            player.position = Vec3(0, 10, 0)

    def input(key):
        global block_pick, RENDER_DISTANCE_HORIZONTAL, RENDER_DISTANCE_VERTICAL
        
        if key == 'k':
            RENDER_DISTANCE_HORIZONTAL = min(128, RENDER_DISTANCE_HORIZONTAL + 4)
            info_text.text = f"[{used_renderer}] Lv:{performance_level} | H:{RENDER_DISTANCE_HORIZONTAL}"
            print(f"渲染距离增加: 水平{RENDER_DISTANCE_HORIZONTAL}")
        elif key == 'l':
            RENDER_DISTANCE_HORIZONTAL = max(4, RENDER_DISTANCE_HORIZONTAL - 4)
            info_text.text = f"[{used_renderer}] Lv:{performance_level} | H:{RENDER_DISTANCE_HORIZONTAL}"
            print(f"渲染距离减少: 水平{RENDER_DISTANCE_HORIZONTAL}")
        
        if key == '1': 
            block_pick = 1
            current_block_text.text = "Grass [1]"
        elif key == '2': 
            block_pick = 2
            current_block_text.text = "Stone [2]"
        elif key == '3': 
            block_pick = 3
            current_block_text.text = "Brick [3]"
        elif key == '4': 
            block_pick = 4
            current_block_text.text = "Gold [4]"
        
        elif key == 'escape': 
            print("保存世界中...")
            save_world(all_blocks)
            application.quit()
            
        elif key == 'f5':
            save_world(all_blocks)
            print("手动保存完成！")
        
        elif key == 'r':
            player.position = Vec3(0, 10, 0)
            print("传送回出生点")
        
        elif key == 'f3':
            visible_count = sum(1 for b in all_blocks if b and b.enabled)
            total = len(all_blocks)
            print("=" * 60)
            print(f"📊 性能统计")
            print(f"  渲染器: {used_renderer} | 性能等级: {performance_level}/5")
            print(f"  地形: {TERRAIN_TYPE}")
            print(f"  世界大小: {WORLD_SIZE}, 地下层数: {WORLD_LAYERS}")
            print(f"  种子: {WORLD_SEED if WORLD_SEED else '随机'}")
            print(f"  总方块: {total} | 可见: {visible_count}")
            if total > 0:
                print(f"  剔除率: {(1-visible_count/total)*100:.1f}%")
            print("=" * 60)

    print("=" * 60)
    print(f"🎮 Minecraft Python Edition 启动完成!")
    print(f"  渲染器: {used_renderer} (性能等级: {performance_level}/5)")
    print(f"  地形类型: {TERRAIN_TYPE}")
    print(f"  世界大小: {WORLD_SIZE}, 地下层数: {WORLD_LAYERS}")
    print(f"  种子: {WORLD_SEED if WORLD_SEED else '随机'}")
    print(f"  玩家位置: ({player.x:.1f}, {player.y:.1f}, {player.z:.1f})")
    print(f"  控制: WASD移动 | 空格跳跃 | 鼠标视角")
    print(f"  左键破坏 | 右键放置 | 1-4选择方块")
    print("=" * 60)

    app.run()
    
except Exception as error:
    import traceback
    print(f"游戏错误: {error}")
    traceback.print_exc()
    try:
        from tkinter import messagebox
        messagebox.showerror("游戏错误", f"错误信息：\n{error}")
    except:
        pass
    input("按 Enter 键退出...")
    exit(-1)
    