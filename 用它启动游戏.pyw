# ========== 启动器完整代码 ==========
import tkinter as tk
import os
import subprocess
import sys
import threading
from tkinter import font as tkfont
import time
from tkinter import messagebox, simpledialog
import random as r
import math
import json
import hashlib
import webbrowser
from datetime import datetime
import pickle
import io
import shutil


os.chdir(os.path.dirname(os.path.abspath(__file__)))


# ========== 共享配置 ==========
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
GAME_DIR = os.path.join(ROOT_DIR, "我的世界")
SAVES_DIR = os.path.join(GAME_DIR, "saves")
TERRAIN_DIR = os.path.join(GAME_DIR, "terrain")
MUSIC_DIR = os.path.join(GAME_DIR, "music")

DEFAULT_SETTINGS = {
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

def load_shared_settings():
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
    settings_file = os.path.join(ROOT_DIR, "launcher_settings.json")
    try:
        allowed_keys = DEFAULT_SETTINGS.keys()
        save_data = {k: v for k, v in settings.items() if k in allowed_keys}
        with open(settings_file, 'w', encoding='utf-8') as f:
            json.dump(save_data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"保存设置失败: {e}")
        return False

def get_world_info(world_path):
    try:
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

settings = load_shared_settings()
music_enabled = settings.get("music_enabled", True)

# ========== 存档检测系统 ==========
def check_world_valid(world_path):
    """检查世界存档是否有效/损坏"""
    try:
        if not os.path.exists(world_path):
            return False, "文件不存在"
        
        # 检查文件大小（空文件或太小可能损坏）
        file_size = os.path.getsize(world_path)
        if file_size < 10:
            return False, "文件已损坏 (文件过小)"
        
        # 尝试加载存档
        with open(world_path, 'rb') as f:
            data = pickle.load(f)
        
        # 检查数据格式
        if isinstance(data, list):
            if len(data) == 0:
                return True, "空世界 (可正常生成)"
            for i, block in enumerate(data[:10]):
                if not isinstance(block, dict):
                    return False, f"存档损坏: 第{i+1}个方块数据无效"
                if 'x' not in block or 'y' not in block or 'z' not in block:
                    return False, f"存档损坏: 第{i+1}个方块缺少坐标"
            return True, "有效"
        
        elif isinstance(data, dict):
            if 'blocks' not in data:
                return False, "存档损坏: 缺少blocks字段"
            
            blocks = data.get('blocks', [])
            if not isinstance(blocks, list):
                return False, "存档损坏: blocks不是列表"
            
            for i, block in enumerate(blocks[:10]):
                if not isinstance(block, dict):
                    return False, f"存档损坏: 第{i+1}个方块数据无效"
                if 'x' not in block or 'y' not in block or 'z' not in block:
                    return False, f"存档损坏: 第{i+1}个方块缺少坐标"
            
            return True, "有效"
        else:
            return False, f"存档损坏: 未知数据格式"
            
    except pickle.UnpicklingError:
        return False, "存档损坏: 无法解析"
    except EOFError:
        return False, "存档损坏: 文件不完整"
    except Exception as e:
        return False, f"存档损坏: {str(e)}"

def get_world_status_color(world_path):
    """获取世界状态的颜色"""
    valid, msg = check_world_valid(world_path)
    if valid:
        return "#44FF44"
    else:
        return "#FF4444"

def get_world_status_text(world_path):
    """获取世界状态文本"""
    valid, msg = check_world_valid(world_path)
    if valid:
        return "✅ 可用"
    else:
        return f"❌ {msg}"

def repair_world(world_path):
    """尝试修复损坏的存档"""
    try:
        # 检查文件是否存在
        if not os.path.exists(world_path):
            return False, "文件不存在"
        
        # 备份原文件
        backup_path = world_path + ".backup"
        try:
            shutil.copy2(world_path, backup_path)
            print(f"已备份到: {backup_path}")
        except Exception as e:
            print(f"备份失败: {e}")
            # 继续尝试修复，即使备份失败
        
        # 读取数据
        with open(world_path, 'rb') as f:
            data = pickle.load(f)
        
        # 修复数据
        if isinstance(data, list):
            # 旧格式 - 转换为新格式
            valid_blocks = []
            for block in data:
                if isinstance(block, dict) and 'x' in block and 'y' in block and 'z' in block:
                    try:
                        block['x'] = int(block['x'])
                        block['y'] = int(block['y'])
                        block['z'] = int(block['z'])
                        valid_blocks.append(block)
                    except:
                        pass
            
            repaired_data = {
                'blocks': valid_blocks,
                'player_x': 0,
                'player_y': 15,
                'player_z': 0,
                'world_size': 14,
                'world_layers': 4,
                'terrain_type': 'perlin',
                'repaired': True,
                'repaired_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            with open(world_path, 'wb') as f:
                pickle.dump(repaired_data, f)
            
            return True, f"已修复！恢复了 {len(valid_blocks)} 个方块 (旧格式转换)"
        
        elif isinstance(data, dict):
            # 新格式 - 修复缺失字段
            # 确保blocks存在
            if 'blocks' not in data:
                data['blocks'] = []
            
            # 过滤无效方块
            valid_blocks = []
            for block in data.get('blocks', []):
                if isinstance(block, dict) and 'x' in block and 'y' in block and 'z' in block:
                    try:
                        block['x'] = int(block['x'])
                        block['y'] = int(block['y'])
                        block['z'] = int(block['z'])
                        valid_blocks.append(block)
                    except:
                        pass
            data['blocks'] = valid_blocks
            
            # 确保必要字段存在
            if 'player_x' not in data:
                data['player_x'] = 0
            if 'player_y' not in data:
                data['player_y'] = 15
            if 'player_z' not in data:
                data['player_z'] = 0
            if 'world_size' not in data:
                data['world_size'] = 14
            if 'world_layers' not in data:
                data['world_layers'] = 4
            if 'terrain_type' not in data:
                data['terrain_type'] = 'perlin'
            
            data['repaired'] = True
            data['repaired_time'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            with open(world_path, 'wb') as f:
                pickle.dump(data, f)
            
            return True, f"已修复！恢复了 {len(valid_blocks)} 个方块"
        
        else:
            return False, f"无法修复: 未知数据格式 {type(data)}"
            
    except pickle.UnpicklingError as e:
        return False, f"存档损坏: 无法解析数据 ({str(e)})"
    except EOFError:
        return False, "存档损坏: 文件不完整"
    except PermissionError:
        return False, "权限错误: 无法访问文件"
    except Exception as e:
        return False, f"修复失败: {str(e)}"

# ========== Splash Texts ==========
splash_texts = [
    "As seen on TV!", "Awesome!", "100% pure!", "May contain nuts!",
    "More polygons!", "Moderately attractive!", "Limited edition!",
    "Flashing letters!", "It's here!", "Best in class!", "It's finished!",
    "Kind of dragon free!", "Excitement!", "More than 500 sold!",
    "One of a kind!", "Heaps of hits on YouTube!", "Indev!",
    "Spiders everywhere!", "Check it out!", "Holy cow, man!",
    "It's a game!", "Made in Sweden!", "Uses LWJGL!",
    "Reticulating splines!", "Minecraft!", "Yaaay!", "Singleplayer!",
    "Keyboard compatible!", "Ingots!", "Exploding creepers!",
    "That's no moon!", "l33t!", "Create!", "Survive!", "Dungeon!",
    "Exclusive!", "The bee's knees!", "Closed source!", "Classy!",
    "Wow!", "Not on steam!", "Oh man!", "Awesome community!",
    "Pixels!", "Teetsuuuuoooo!", "Kaaneeeedaaaa!", "Now with difficulty!",
    "Enhanced!", "90% bug free!", "Pretty!", "12 herbs and spices!",
    "Fat free!", "Absolutely no memes!", "Free dental!",
    "Ask your doctor!", "Cloud computing!", "Legal in Finland!",
    "Hard to label!", "Technically good!", "Bringing home the bacon!",
    "Indie!", "GOTY!", "Ceci n'est pas une title screen!",
    "Euclidian!", "Now in 3D!", "Inspirational!", "Herregud!",
    "Complex cellular automata!", "Yes, sir!", "Played by cowboys!",
    "Now on OpenGL 3.3 core profile!", "Now on Vulkan 1.2!",
    "Thousands of colors!", "Try it!", "Age of Wonders is better!",
    "Try the mushroom stew!", "Sensational!", "Hot tamale, hot hot tamale!",
    "Play him off, keyboard cat!", "Guaranteed!", "Macroscopic!",
    "Bring it on!", "Random splash!", "Call your mother!",
    "Monster infighting!", "Loved by millions!", "Ultimate edition!",
    "Freaky!", "You've got a brand new key!", "Water proof!",
    "Uninflammable!", "Whoa, dude!", "All inclusive!",
    "Tell your friends!", "NP is not in P!", "Music by C418!",
    "Livestreamed!", "Haunted!", "Polynomial!", "Terrestrial!",
    "All is full of love!", "Full of stars!", "Scientific!",
    "Not as cool as Spock!", "Collaborate and listen!",
    "Never dig down!", "Take frequent breaks!", "Not linear!",
    "Han shot first!", "Nice to meet you!", "Buckets of lava!",
    "Ride the pig!", "Larger than Earth!", "sqrt(-1) love you!",
    "Phobos anomaly!", "Punching wood!", "Falling off cliffs!",
    "1% sugar!", "150% hyperbole!", "Synecdoche!", "Let's danec!",
    "Seecret Friday update!", "Reference implementation!",
    "Kiss the sky!", "20 GOTO 10!", "Verlet integration!",
    "Peter Griffin!", "Do not distribute!", "Cogito ergo sum!",
    "4815162342 lines of code!", "A skeleton popped out!",
    "The sum of its parts!", "BTAF used to be good!", "I miss ADOM!",
    "umop-apisdn!", "OICU812!", "Bring me Ray Cokes!",
    "Finger-licking!", "Thematic!", "Pneumatic!", "Sublime!",
    "Octagonal!", "Une baguette!", "Gargamel plays it!",
    "Rita is the new top dog!", "SWM forever!", "Representing Edsbyn!",
    "Matt Damon!", "Supercalifragilisticexpialidocious!",
    "Consummate V's!", "Cow Tools!", "Double buffered!",
    "Fan fiction!", "Flaxkikare!", "Jason! Jason! Jason!",
    "Hotter than the sun!", "Internet enabled!", "Autonomous!",
    "Engage!", "Fantasy!", "DRR! DRR! DRR!",
    "Kick it root down!", "Regional resources!", "Woo, facepunch!",
    "Woo, somethingawful!", "Woo, tigsource!", "Woo, worldofminecraft!",
    "Woo, reddit!", "Woo, 2pp!", "Google anlyticsed!",
    "Now supports åäö!", "Give us Gordon!", "Tip your waiter!",
    "Very fun!", "12345 is a bad password!",
    "Vote for net neutrality!", "Lives in a pineapple under the sea!",
    "MAP11 has two names!", "Omnipotent!", "Gasp!", "...!",
    "Bees, bees, bees, bees!", "Jag känner en bot!",
    "Haha, LOL!", "Hampsterdance!", "Menger sponge!",
    "idspispopd!", "Eple (original edit)!", "So fresh, so clean!",
    "Slow acting portals!", "Try the Nether!",
    "Don't look directly at the bugs!", "Oh, ok, Pigmen!",
    "Finally with ladders!", "Scary!",
    "Play Minecraft, Watch Topgear, Get Pig!", "Twittered about!",
    "Jump up, jump up, and get down!", "Joel is neat!",
    "A riddle, wrapped in a mystery!",
    "This parrot is no more! It has ceased to be!",
    "Welcome to your Doom!", "Stay a while, stay forever!",
    "Stay a while and listen!", "Treatment for your rash!",
    "\"Autological\" is!", "Information wants to be free!",
    "\"Almost never\" is an interesting concept!", "Lots of truthiness!",
    "The creeper is a spy!", "Turing complete!",
    "It's groundbreaking!", "Let our battle's begin!",
    "The sky is the limit!", "Jeb has amazing hair!",
    "Ryan also has amazing hair!", "Casual gaming!", "Undefeated!",
    "Kinda like Lemmings!", "Follow the train, CJ!",
    "Leveraging synergy!", "Check out the far lands!", "90210!",
    "Tyrion would love it!", "Also try VVVVVV!",
    "Also try Super Meat Boy!", "Also try Terraria!",
    "Also try Mount And Blade!", "Also try Project Zomboid!",
    "Also try World of Goo!", "Also try Limbo!",
    "Also try Pixeljunk Shooter!", "Also try Braid!",
    "That's super!", "Bread is pain!", "Read more books!",
    "Khaaaaaaaaan!", "Less addictive than TV Tropes!",
    "More addictive than lemonade!", "Bigger than a bread box!",
    "Millions of peaches!", "Fnord!", "This is my true form!",
    "Don't bother with the clones!", "Pumpkinhead!", "Made by Jeb!",
    "Has an ending!", "Finally complete!", "Feature packed!",
    "Boots with the fur!", "Stop, hammertime!", "Testificates!",
    "Conventional!", "Homeomorphic to a 3-sphere!",
    "Doesn't avoid double negatives!", "Place ALL the blocks!",
    "Does barrel rolls!", "Meeting expectations!",
    "PC gaming since 1873!", "Ghoughpteighbteau tchoghs!",
    "Déjà vu!", "Got your nose!", "Haley loves Elan!",
    "Afraid of the big, black bat!", "Doesn't use the U-word!",
    "Child's play!", "See you next Friday or so!",
    "From the streets of Södermalm!", "150 bpm for 400000 minutes!",
    "Technologic!", "Funk soul brother!", "Pumpakungen!",
    "日本ハロー！", "한국 안녕하세요!", "Helo Cymru!",
    "Cześć Polsko!", "你好中国！", "Γεια σου Ελλάδα!",
    "My life for Aiur!", "Lennart lennart = new Lennart();",
    "I see your vocabulary has improved!", "Who put it there?",
    "You can't explain that!", "if not ok then return end",
    "§1C§2o§3l§4o§5r§6m§7a§8t§9i§ac", "§kFUNKY LOL",
    "Big Pointy Teeth!", "Bekarton guards the gate!",
    "Mmmph, mmph!", "Don't feed avocados to parrots!",
    "Swords for everyone!", "Plz reply to my tweet!",
    ".party()!", "Take her pillow!", "Put that cookie down!",
    "Pretty scary!", "I have a suggestion.", "Now with extra hugs!",
    "Java 16 + 1 + 4 * 2 = 25!", "Woah.", "HURNERJSGER?",
    "What's up, Doc?", "Now contains 32 random daily cats!",
    "That's Numberwang!", "pls rt", "Do you want to join my server?",
    "Put a little fence around it!", "Throw a blanket over it!",
    "One day, somewhere in the future, my work will be quoted!",
    "Now with additional stuff!", "Extra things!",
    "Yay, puppies for everyone!", "So sweet, like a nice bon bon!",
    "Very influential in its circle!", "Now With Multiplayer!",
    "Rise from your grave!",
    "Warning! A huge battleship \"STEVE\" is approaching fast!",
    "Blue warrior shot the food!", "Run, coward! I hunger!",
    "Flavor with no seasoning!", "Strange, but not a stranger!",
    "Tougher than diamonds, rich like cream!", "It swings, it jives!",
    "Cruising streets for gold!",
    "Take an eggbeater and beat it against a skillet!",
    "Make me a table, a funky table!",
    "Take the elevator to the mezzanine!",
    "Stop being reasonable, this is the Internet!", "/give @a hugs 64",
    "This is good for Realms.",
    "Any computer is a laptop if you're brave enough!",
    "Do it all, everything!", "Where there is not light, there can spider!",
    "GNU Terry Pratchett", "More Digital!", "doot doot",
    "Falling with style!", "There's no stopping the Trollmaso",
    "Throw yourself at the ground and miss", "Rule #1: it's never my fault",
    "Replaced molten cheese with blood?",
    "Absolutely fixed relatively broken coordinates", "Boats FTW",
    "Javalicious edition", "Should not be played while driving",
    "You're going too fast!", "Don't feed chocolate to parrots!",
    "The true meaning of covfefe", "An illusion! What are you hiding?",
    "Something's not quite right...", "Thank you for the fish!",
    "All rumors are true!", "Truly gone fishing!", "Rainbow turtle?",
    "Something funny!", "I need more context.", "Ahhhhhh!",
    "Don't worry, be happy!", "Water bottle!", "What's the question?",
    "Plant a tree!", "Go to the dentist!", "What do you expect?",
    "Look mum, I'm in a splash!", "It came from space.",
    "Awesome game design right there!", "Ph1lza had a good run!",
    "15 years of Mining and Crafting!", "Ping the human!",
    "In case it isn't obvious, foxes aren't players.", "Buzzy Bees!",
    "Minecraft Java Edition presents: Disgusting Bugs",
    "Wash your hands!", "Soap and water!", "Support local businesses!",
    "Stay home and play games!", "Stay safe!", "Stay strong!",
    "Cough or sneeze into your elbow!", "Don't touch your face!",
    "Support elderly relatives and friends!", "Prepare, but don't hoard!",
    "Gamers unite – separately in your own homes!",
    "Save the world – stay inside!", "Shop for your elders!",
    "Hang out with your friends online!", "Honey, I grew the bees!",
    "Find your claw!", "Everybody do the Leif!", "<3 Max & 99 & Ducky!",
    "Bushy eyebrows!", "Edit is a name!", "From free range developers!",
    "Music by Lena Raine!", "Aww man!", "#minecraftfarms",
    "And my pickaxe!", "Envision! Create! Share!", "Fabulous graphics!",
    "Also try Minecraft Dungeons!", "Vanilla!", "May contain traces of citrus!",
    "Zoglin!?", "Black lives matter!", "Be anti-racist!",
    "Learn about allyship!", "Speak OUT against injustice and UP for equality!",
    "Amplify and listen to BIPOC voices!", "Educate your friends on anti-racism!",
    "Support the BIPOC community and creators!",
    "Stand up for equality in your community!",
    "[this splash text is now available]", "Contains simulated goats!",
    "Home-made!", "There's <<a cat on ,my keyboard!~",
    "The cutest predator you'll ever meet!", "Now you are thinking with pistons!",
    "Get to the coppah!", "Board game version also available!",
    "Honey, I waxed the copper!", "Plant-based light sources!",
    "Made by \"real\" people!", "Shriek like a Sculk Shrieker!",
    "Who let the frogs out?", "RIBBIT!", "Croak team!",
    "Nooooooooooooo!", "Flower forest TM perfume", "Hat Fridays!",
    "Technoblade never dies!", "You are valid!", "I'm glad you're here!",
    "You are welcome here!", "Your gender is valid!",
    "Contains infinite genders!", "Made with lave!", "This sand is sus",
    "Remember to brush your... ...teeth", "Has working bookshelves!",
    "Sniff sniff...", "Place hanging sign here", "Joule is neat too!",
    "Music by Aaron Cherof!", "Music by Kumi Tanioka!", "Music by Amos Roddy!",
    "Flint and Steel!", "Chicken Jockey!",
    "One does not simply walk to the Far Lands", "Music by Hyper Potions!",
    "Music by fingerspit!", "Teachers gonna teach",
    "An enderman stole my homework", "Kid tested, teacher approved!",
    "Diamonds! Nope, Lapis.", "Not too cool for school!"
]

# ========== Turtle 启动画面 ==========
try:
    import turtle as t
    t.speed(0)
    t.tracer(0)
    t.color("white")
    screen = t.Screen()
    t.goto(-250, -265)
    t.clear()
    
    bg_image = "我的世界/terrain/MojangStudios.png"
    if os.path.exists(bg_image):
        t.bgpic(bg_image)
    
    canvas = screen.getcanvas()
    canvas.config(cursor="none")
    root = canvas.winfo_toplevel()
    root.attributes('-fullscreen', True)
    t.ht()
    t.pensize(2)
    t.speed(1)
    
    for i in range(45):
        for j in range(6):
            t.goto(t.xcor(),-261)
            t.goto(t.xcor(),-288)
            t.forward(2)
            time.sleep(0.05)
        t.update()
    
    time.sleep(0.5)
    t.bye()
except:
    print("跳过启动画面")

# ========== 音乐播放 ==========
music_thread = None
stop_music = False
current_music = None

def play_wav_music_loop():
    global stop_music, current_music
    music_list = ["C418 - Moog City 2.wav", "C418.wav"]
    current_music = music_list[r.randint(0, len(music_list)-1)]
    print(f"播放音乐: {current_music}")
    music_path = os.path.join(MUSIC_DIR, current_music)
    if not os.path.exists(music_path):
        print("找不到音乐文件，跳过播放")
        return
    while not stop_music:
        try:
            import winsound
            winsound.PlaySound(music_path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
            while not stop_music:
                time.sleep(0.5)
        except Exception as e:
            print(f"winsound播放失败: {e}")
            try:
                try:
                    import pygame
                    pygame.mixer.init()
                    pygame.mixer.music.load(music_path)
                    pygame.mixer.music.play(-1)
                    while not stop_music:
                        time.sleep(0.5)
                    pygame.mixer.music.stop()
                except ImportError:
                    print("建议安装pygame以获得更好的音乐播放支持: pip install pygame")
                    break
            except Exception as e2:
                print(f"播放背景音乐失败: {e2}")
                break

def start_background_music():
    global music_thread, stop_music
    if not music_enabled:
        return
    stop_music = False
    if not os.path.exists(MUSIC_DIR):
        print("音乐目录不存在")
        return
    music_list = ["C418 - Moog City 2.wav", "C418.wav"]
    found_music = None
    for music_file in music_list:
        music_path = os.path.join(MUSIC_DIR, music_file)
        if os.path.exists(music_path):
            found_music = music_file
            break
    if not found_music:
        print("未找到任何音乐文件")
        return
    try:
        import winsound
        music_path = os.path.join(MUSIC_DIR, found_music)
        winsound.PlaySound(music_path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
        print(f"背景音乐已启动: {found_music}")
        return
    except Exception as e:
        print(f"winsound启动失败: {e}")
        music_thread = threading.Thread(target=play_wav_music_loop, daemon=True)
        music_thread.start()

def stop_background_music():
    global stop_music
    stop_music = True
    # winsound 异步循环播放必须用 PlaySound(None, 0) 才能真正停止；
    # SND_PURGE 对 SND_ASYNC|SND_LOOP 常被忽略，仅作补充清理。
    try:
        import winsound
        winsound.PlaySound(None, 0)
    except:
        pass
    try:
        import winsound
        winsound.PlaySound(None, winsound.SND_PURGE)
    except:
        pass
    # pygame 兜底（若曾走 pygame 分支）
    try:
        import pygame
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
    except:
        pass

try:
    from PIL import Image, ImageTk
except ImportError:
    import subprocess
    print("正在安装Pillow...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pillow"])
    from PIL import Image, ImageTk

# ========== 工具函数 ==========
def center_window(window, width=1000, height=600):
    screen_width = window.winfo_screenwidth()
    screen_height = window.winfo_screenheight()
    x = (screen_width - width) // 2
    y = (screen_height - height) // 2
    window.geometry(f"{width}x{height}+{x}+{y}")

def restart_launcher():
    global stop_music
    stop_music = True
    try:
        stop_background_music()
    except:
        pass
    time.sleep(0.2)
    root.quit()
    python = sys.executable
    os.execl(python, python, *sys.argv)

def start_game(world_name=None):
    """启动游戏 - 隐藏启动器，等待游戏结束后恢复"""
    global stop_music
    stop_music = True
    # 真正停止背景音乐（winsound 异步循环播放不受 stop_music 标志控制）
    try:
        stop_background_music()
    except:
        pass
    time.sleep(0.2)
    possible_paths = [
        os.path.join(GAME_DIR, "Minecraft.exe"),
        os.path.join(GAME_DIR, "Minecraft.pyw"),
        os.path.join(ROOT_DIR, "Minecraft.exe"),
        os.path.join(ROOT_DIR, "Minecraft.pyw"),
    ]
    game_found = None
    for game_path in possible_paths:
        if os.path.exists(game_path):
            game_found = game_path
            break
    if game_found:
        print(f"启动游戏: {game_found}")
        try:
            if game_found.endswith('.exe'):
                if world_name:
                    proc = subprocess.Popen([game_found, world_name], shell=True)
                else:
                    proc = subprocess.Popen([game_found], shell=True)
            else:
                if world_name:
                    proc = subprocess.Popen([sys.executable, game_found, world_name], shell=True)
                else:
                    proc = subprocess.Popen([sys.executable, game_found], shell=True)
            
            # 隐藏启动器窗口
            root.withdraw()
            
            # 在后台线程等待游戏结束
            def wait_for_game():
                try:
                    proc.wait()
                except:
                    pass
                # 游戏结束后恢复启动器
                root.after(0, root.deiconify)
                # 重启音乐
                global music_enabled, music_started
                music_started = False
                if music_enabled:
                    start_background_music()
                # 置顶窗口
                root.after(0, lambda: root.lift())
                root.after(0, lambda: root.focus_force())
            
            threading.Thread(target=wait_for_game, daemon=True).start()
            
        except Exception as e:
            messagebox.showerror("错误", f"无法启动游戏:\n{str(e)}")
            root.deiconify()
    else:
        messagebox.showerror("错误", "找不到游戏文件！\n请确保游戏文件在正确的目录中。")

def start_game2():
    show_world_manager()

def create_mc_button(parent, text, command, font_size=16, tooltip=None):
    frame = tk.Frame(parent, bg="#000000", bd=0, highlightthickness=0)
    outer_frame = tk.Frame(frame, bg="#3C3C3C", bd=2, relief="raised")
    outer_frame.pack(padx=2, pady=2)
    inner_frame = tk.Frame(outer_frame, bg="#1E1E1E", bd=2, relief="sunken")
    inner_frame.pack(padx=1, pady=1)
    button = tk.Button(
        inner_frame,
        text=text,
        command=command,
        bg="#8B8B8B",
        fg="#FFFFFF",
        activebackground="#A0A0A0",
        activeforeground="#FFFF00",
        font=("Minecraft", font_size, "bold") if "Minecraft" in tk.font.families() else ("Arial", font_size, "bold"),
        relief="flat",
        bd=0,
        padx=30,
        pady=8,
        cursor="hand2",
        width=20
    )
    button.pack(padx=2, pady=2)
    if tooltip:
        def show_tooltip(event):
            tooltip_window = tk.Toplevel(root)
            tooltip_window.wm_overrideredirect(True)
            tooltip_window.wm_geometry(f"+{event.x_root+10}+{event.y_root+10}")
            label = tk.Label(tooltip_window, text=tooltip, bg="#FFFFAA", fg="#000000", 
                           relief="solid", borderwidth=1, padx=5, pady=3)
            label.pack()
            def hide_tooltip():
                tooltip_window.destroy()
            button.bind("<Leave>", lambda e: hide_tooltip())
        button.bind("<Enter>", show_tooltip)
    return frame

def get_pkl_worlds():
    if not os.path.exists(SAVES_DIR):
        return []
    worlds = []
    for file in os.listdir(SAVES_DIR):
        if file.endswith('.pkl'):
            file_path = os.path.join(SAVES_DIR, file)
            mtime = os.path.getmtime(file_path)
            world_name = file.replace('.pkl', '')
            try:
                with open(file_path, 'rb') as f:
                    data = pickle.load(f)
            except:
                pass
            worlds.append({
                'name': world_name,
                'path': file_path,
                'file': file,
                'last_modified': mtime,
                'last_modified_str': datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
            })
    return sorted(worlds, key=lambda x: x['last_modified'], reverse=True)

# ========== 世界管理器 ==========
temp_world_preview = {}

def create_new_world_dialog():
    """创建新世界对话框 - 带地形预览和玩家信息"""
    global temp_world_preview
    
    world_window = tk.Toplevel(root)
    world_window.title("创建新世界")
    world_window.geometry("800x680")
    world_window.configure(bg="#1E1E1E")
    world_window.resizable(False, False)
    
    screen_width = world_window.winfo_screenwidth()
    screen_height = world_window.winfo_screenheight()
    x = (screen_width - 800) // 2
    y = (screen_height - 680) // 2
    world_window.geometry(f"800x680+{x}+{y}")
    
    title_label = tk.Label(
        world_window, 
        text="🌍 创建新世界", 
        font=("Arial", 22, "bold"), 
        bg="#1E1E1E", 
        fg="#FFFFFF"
    )
    title_label.pack(pady=10)
    
    main_frame = tk.Frame(world_window, bg="#1E1E1E")
    main_frame.pack(fill="both", expand=True, padx=20, pady=10)
    
    left_frame = tk.Frame(main_frame, bg="#2D2D2D", relief="ridge", bd=2)
    left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
    
    right_frame = tk.Frame(main_frame, bg="#2D2D2D", relief="ridge", bd=2)
    right_frame.pack(side="right", fill="both", expand=True)
    
    # ===== 左栏 - 世界设置 =====
    settings_frame = tk.Frame(left_frame, bg="#2D2D2D")
    settings_frame.pack(fill="both", expand=True, padx=15, pady=15)
    
    # 世界名称
    tk.Label(
        settings_frame, 
        text="📝 世界名称:", 
        bg="#2D2D2D", 
        fg="#FFFFFF", 
        font=("Arial", 11)
    ).pack(anchor="w", pady=(0, 2))
    
    name_var = tk.StringVar(value="新世界")
    name_entry = tk.Entry(
        settings_frame, 
        textvariable=name_var, 
        bg="#3C3C3C", 
        fg="#FFFFFF", 
        font=("Arial", 11),
        relief="flat",
        insertbackground="#FFFFFF"
    )
    name_entry.pack(fill="x", pady=(0, 12))
    
    # 种子
    tk.Label(
        settings_frame, 
        text="🔢 种子 (留空随机):", 
        bg="#2D2D2D", 
        fg="#FFFFFF", 
        font=("Arial", 11)
    ).pack(anchor="w", pady=(0, 2))
    
    seed_var = tk.StringVar(value="")
    seed_entry = tk.Entry(
        settings_frame, 
        textvariable=seed_var, 
        bg="#3C3C3C", 
        fg="#FFFFFF", 
        font=("Arial", 11),
        relief="flat",
        insertbackground="#FFFFFF"
    )
    seed_entry.pack(fill="x", pady=(0, 12))
    
    # 世界大小
    tk.Label(
        settings_frame, 
        text="📐 世界大小 (半径):", 
        bg="#2D2D2D", 
        fg="#FFFFFF", 
        font=("Arial", 11)
    ).pack(anchor="w", pady=(0, 2))
    
    size_var = tk.IntVar(value=14)
    size_scale = tk.Scale(
        settings_frame, 
        from_=4, 
        to=30, 
        orient="horizontal",
        variable=size_var,
        bg="#2D2D2D", 
        fg="#FFFFFF",
        length=200,
        troughcolor="#3C3C3C",
        highlightthickness=0
    )
    size_scale.pack(anchor="w", pady=(0, 4))
    size_label = tk.Label(
        settings_frame, 
        text="当前: 14", 
        bg="#2D2D2D", 
        fg="#88FF88", 
        font=("Arial", 9)
    )
    size_label.pack(anchor="w", pady=(0, 8))
    
    def update_size_label(val):
        size_label.config(text=f"当前: {val}")
    size_scale.config(command=update_size_label)
    
    # 地下层数
    tk.Label(
        settings_frame, 
        text="⛏️ 地下层数:", 
        bg="#2D2D2D", 
        fg="#FFFFFF", 
        font=("Arial", 11)
    ).pack(anchor="w", pady=(0, 2))
    
    layers_var = tk.IntVar(value=4)
    layers_scale = tk.Scale(
        settings_frame, 
        from_=1, 
        to=8, 
        orient="horizontal",
        variable=layers_var,
        bg="#2D2D2D", 
        fg="#FFFFFF",
        length=200,
        troughcolor="#3C3C3C",
        highlightthickness=0
    )
    layers_scale.pack(anchor="w", pady=(0, 4))
    layers_label = tk.Label(
        settings_frame, 
        text="当前: 4", 
        bg="#2D2D2D", 
        fg="#88FF88", 
        font=("Arial", 9)
    )
    layers_label.pack(anchor="w", pady=(0, 8))
    
    def update_layers_label(val):
        layers_label.config(text=f"当前: {val}")
    layers_scale.config(command=update_layers_label)
    
    # 地形类型
    tk.Label(
        settings_frame, 
        text="🏔️ 地形类型:", 
        bg="#2D2D2D", 
        fg="#FFFFFF", 
        font=("Arial", 11)
    ).pack(anchor="w", pady=(0, 2))
    
    terrain_var = tk.StringVar(value="perlin")
    terrain_frame2 = tk.Frame(settings_frame, bg="#2D2D2D")
    terrain_frame2.pack(anchor="w", pady=(0, 12))
    
    tk.Radiobutton(
        terrain_frame2,
        text="柏林噪声 (起伏)",
        variable=terrain_var,
        value="perlin",
        bg="#2D2D2D",
        fg="#FFFFFF",
        selectcolor="#2D2D2D",
        font=("Arial", 10)
    ).pack(side="left", padx=(0, 15))
    
    tk.Radiobutton(
        terrain_frame2,
        text="平坦",
        variable=terrain_var,
        value="flat",
        bg="#2D2D2D",
        fg="#FFFFFF",
        selectcolor="#2D2D2D",
        font=("Arial", 10)
    ).pack(side="left")
    
    def generate_preview():
        try:
            seed_text = seed_var.get().strip()
            if seed_text:
                try:
                    seed = int(seed_text)
                except ValueError:
                    seed = hash(seed_text) % 1000000
            else:
                seed = r.randint(-999999999, 999999999)
            
            size = size_var.get()
            layers = layers_var.get()
            terrain = terrain_var.get()
            
            block_estimate = (size*2+1)**2 * layers
            
            preview_info = f"""📊 世界预览

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🌱 世界信息:
  名称: {name_var.get()}
  种子: {seed}
  大小: {size} x {size}
  层数: {layers}
  地形: {"🏔️ 起伏" if terrain == "perlin" else "🏞️ 平坦"}

📦 预计方块数: ~{block_estimate:,}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

👤 玩家初始信息:
  X: 0
  Y: 15 (地面以上)
  Z: 0
  视角: 朝北 (0°)

🎮 游戏设置:
  渲染器: {settings.get('renderer', 'auto')}
  视野角度: {settings.get('view_angle', 80)}°
  渲染距离: {settings.get('render_distance_horizontal', 24)} 格
  最大FPS: {settings.get('max_fps', 60)}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 提示:
  • 创建后可在游戏中修改
  • 按 F3 查看调试信息
  • 按 ESC 保存并退出
  • 按 R 传送回出生点"""
            
            preview_text.config(state="normal")
            preview_text.delete(1.0, tk.END)
            preview_text.insert(tk.END, preview_info)
            preview_text.config(state="disabled")
            
            temp_world_preview = {
                'seed': seed,
                'size': size,
                'layers': layers,
                'terrain': terrain
            }
            
        except Exception as e:
            messagebox.showerror("错误", f"生成预览失败: {e}")
    
    # ===== 右栏 - 预览区域 =====
    preview_frame = tk.Frame(right_frame, bg="#1E1E1E")
    preview_frame.pack(fill="both", expand=True, padx=10, pady=10)
    
    preview_label = tk.Label(
        preview_frame,
        text="📊 世界预览",
        font=("Arial", 14, "bold"),
        bg="#1E1E1E",
        fg="#FFFB00"
    )
    preview_label.pack(pady=(0, 10))
    
    preview_text = tk.Text(
        preview_frame,
        bg="#0D0D0D",
        fg="#88FF88",
        font=("Consolas", 10),
        relief="flat",
        height=22,
        width=38
    )
    preview_text.pack(fill="both", expand=True)
    preview_text.insert(tk.END, "点击「生成预览」查看世界信息")
    preview_text.config(state="disabled")
    
    # 按钮框架
    btn_frame = tk.Frame(preview_frame, bg="#1E1E1E")
    btn_frame.pack(pady=10)
    
    def create_preview_btn(text, command, color="#8B8B8B"):
        btn = tk.Button(
            btn_frame,
            text=text,
            command=command,
            bg=color,
            fg="#FFFFFF",
            font=("Arial", 10, "bold"),
            padx=15,
            pady=6,
            cursor="hand2",
            relief="flat"
        )
        return btn
    
    preview_btn = create_preview_btn("🔄 生成预览", generate_preview, "#4A6A8A")
    preview_btn.pack(side="left", padx=5)
    
    def confirm_create():
        world_name = name_var.get().strip()
        if not world_name:
            messagebox.showwarning("提示", "请输入世界名称")
            return
        
        if not os.path.exists(SAVES_DIR):
            os.makedirs(SAVES_DIR)
        
        world_path = os.path.join(SAVES_DIR, f"{world_name}.pkl")
        if os.path.exists(world_path):
            if not messagebox.askyesno("确认", f"世界 '{world_name}' 已存在，是否覆盖？"):
                return
        
        seed_text = seed_var.get().strip()
        if seed_text:
            try:
                seed = int(seed_text)
            except ValueError:
                seed = hash(seed_text) % 1000000
        else:
            seed = r.randint(-999999999, 999999999)
        
        size = size_var.get()
        layers = layers_var.get()
        terrain = terrain_var.get()
        
        world_data = {
            'blocks': [],
            'player_x': 0,
            'player_y': 15,
            'player_z': 0,
            'player_rotation_x': 0,
            'player_rotation_y': 0,
            'seed': seed,
            'world_size': size,
            'world_layers': layers,
            'terrain_type': terrain,
            'created_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'game_version': "1.0.0"
        }
        
        try:
            with open(world_path, 'wb') as f:
                pickle.dump(world_data, f)
            
            settings = load_shared_settings()
            settings['world_size'] = size
            settings['world_layers'] = layers
            settings['terrain_type'] = terrain
            save_shared_settings(settings)
            
            messagebox.showinfo("成功", f"✅ 世界 '{world_name}' 已创建！\n\n种子: {seed}\n大小: {size}\n层数: {layers}")
            world_window.destroy()
            
            if messagebox.askyesno("启动游戏", f"是否立即进入 '{world_name}'？"):
                start_game(world_name)
            
        except Exception as e:
            messagebox.showerror("错误", f"创建失败: {e}")
    
    create_btn = create_preview_btn("✅ 创建世界", confirm_create, "#4CAF50")
    create_btn.pack(side="left", padx=5)
    
    cancel_btn = create_preview_btn("❌ 取消", world_window.destroy, "#d32f2f")
    cancel_btn.pack(side="left", padx=5)
    
    world_window.after(200, generate_preview)

def show_world_manager():
    world_window = tk.Toplevel(root)
    world_window.title("游戏世界")
    world_window.geometry("700x520")
    world_window.configure(bg="#1E1E1E")
    world_window.resizable(False, False)
    
    screen_width = world_window.winfo_screenwidth()
    screen_height = world_window.winfo_screenheight()
    x = (screen_width - 700) // 2
    y = (screen_height - 520) // 2
    world_window.geometry(f"700x520+{x}+{y}")
    
    title_label = tk.Label(world_window, text="🌍 游戏世界", 
                          font=("Arial", 20, "bold"), bg="#1E1E1E", fg="#FFFFFF")
    title_label.pack(pady=10)
    
    list_frame = tk.Frame(world_window, bg="#2D2D2D")
    list_frame.pack(fill="both", expand=True, padx=20, pady=10)
    
    scrollbar = tk.Scrollbar(list_frame)
    scrollbar.pack(side="right", fill="y")
    
    world_listbox = tk.Listbox(
        list_frame, 
        bg="#3C3C3C", 
        fg="#FFFFFF", 
        selectbackground="#4A4A4A", 
        selectforeground="#FFFF00",
        font=("Consolas", 11), 
        yscrollcommand=scrollbar.set,
        height=12
    )
    world_listbox.pack(side="left", fill="both", expand=True)
    scrollbar.config(command=world_listbox.yview)
    
    # 状态显示标签
    status_label = tk.Label(
        world_window,
        text="请选择一个世界",
        font=("Arial", 10),
        bg="#1E1E1E",
        fg="#888888"
    )
    status_label.pack(pady=5)
    
    world_list = []
    
    def refresh_world_list():
        world_listbox.delete(0, tk.END)
        nonlocal world_list
        worlds = get_pkl_worlds()
        world_list = []
        if worlds:
            for world in worlds:
                valid, msg = check_world_valid(world['path'])
                if valid:
                    status_icon = "✅"
                    status_color = "#44FF44"
                else:
                    status_icon = "❌"
                    status_color = "#FF4444"
                
                info = get_world_info(world['path'])
                block_count = info['blocks'] if info else 0
                display_text = f"{status_icon} {world['name']}  ({block_count} 方块) [{world['last_modified_str']}]"
                world_listbox.insert("end", display_text)
                world_list.append(world)
                
                if not valid:
                    world_listbox.itemconfig(world_listbox.size() - 1, fg=status_color)
        else:
            world_listbox.insert("end", "没有找到世界存档")
            world_listbox.itemconfig(0, fg="#666666")
        
        update_status()
    
    def get_selected_world():
        selection = world_listbox.curselection()
        if selection and selection[0] < len(world_list):
            return world_list[selection[0]]
        return None
    
    def update_status():
        world = get_selected_world()
        if world:
            valid, msg = check_world_valid(world['path'])
            if valid:
                status_label.config(text=f"✅ '{world['name']}' 状态: 可用", fg="#44FF44")
            else:
                status_label.config(text=f"❌ '{world['name']}' 状态: {msg}", fg="#FF4444")
        else:
            status_label.config(text="请选择一个世界", fg="#888888")
    
    def select_world_and_start():
        world = get_selected_world()
        if not world:
            messagebox.showwarning("提示", "请先选择一个世界")
            return
        
        valid, msg = check_world_valid(world['path'])
        if not valid:
            messagebox.showerror("错误", f"无法启动损坏的世界!\n\n{msg}\n\n请尝试修复或删除该世界。")
            return
        
        world_window.destroy()
        start_game(world['name'])
    
    def repair_selected_world():
        world = get_selected_world()
        if not world:
            messagebox.showwarning("提示", "请先选择一个世界")
            return
        
        valid, msg = check_world_valid(world['path'])
        if valid:
            messagebox.showinfo("提示", f"世界 '{world['name']}' 是有效的，无需修复。")
            return
        
        if messagebox.askyesno("确认修复", f"世界 '{world['name']}' 已损坏!\n\n{msg}\n\n是否尝试修复？\n\n(会创建备份)"):
            success, result = repair_world(world['path'])
            if success:
                messagebox.showinfo("成功", f"✅ 世界已修复!\n\n{result}")
                refresh_world_list()
            else:
                messagebox.showerror("错误", f"修复失败: {result}")
    
    def delete_world():
        world = get_selected_world()
        if not world:
            messagebox.showwarning("提示", "请先选择一个世界")
            return
        
        world_name = world['name']
        if messagebox.askyesno("确认删除", f"确定要删除世界 '{world_name}' 吗？\n此操作不可恢复！"):
            try:
                os.remove(world['path'])
                messagebox.showinfo("成功", f"世界 '{world_name}' 已删除")
                refresh_world_list()
            except Exception as e:
                messagebox.showerror("错误", f"删除失败: {e}")
    
    def create_world_manager_button(text, command, bg="#8B8B8B"):
        btn = tk.Button(
            button_frame, 
            text=text, 
            command=command,
            bg=bg, 
            fg="#FFFFFF", 
            font=("Arial", 10, "bold"),
            padx=15, 
            pady=5, 
            cursor="hand2",
            relief="flat"
        )
        btn.pack(side="left", padx=5)
        return btn
    
    button_frame = tk.Frame(world_window, bg="#1E1E1E")
    button_frame.pack(pady=10)
    
    create_world_manager_button("▶ 启动世界", select_world_and_start, "#4CAF50")
    create_world_manager_button("➕ 创建新世界", create_new_world_dialog, "#2196F3")
    create_world_manager_button("🔧 修复世界", repair_selected_world, "#FF9800")
    create_world_manager_button("🗑️ 删除世界", delete_world, "#d32f2f")
    create_world_manager_button("🔄 刷新", refresh_world_list, "#607D8B")
    create_world_manager_button("❌ 关闭", world_window.destroy, "#757575")
    
    # 绑定选择事件
    world_listbox.bind('<<ListboxSelect>>', lambda e: update_status())
    world_listbox.bind('<Double-Button-1>', lambda e: select_world_and_start())
    
    # 初始加载
    refresh_world_list()

def show_settings():
    settings_window = tk.Toplevel(root)
    settings_window.title("设置")
    settings_window.geometry("500x780")
    settings_window.configure(bg="#1E1E1E")
    
    title_label = tk.Label(settings_window, text="⚙️ 设置", 
                          font=("Arial", 20, "bold"), bg="#1E1E1E", fg="#FFFFFF")
    title_label.pack(pady=10)
    
    settings_frame = tk.Frame(settings_window, bg="#1E1E1E")
    settings_frame.pack(fill="both", expand=True, padx=30, pady=10)
    
    current_settings = load_shared_settings()
    
    music_var = tk.BooleanVar(value=current_settings.get("music_enabled", True))
    tk.Checkbutton(settings_frame, text="🎵 启用背景音乐", variable=music_var,
                  bg="#1E1E1E", fg="#FFFFFF", selectcolor="#2D2D2D",
                  font=("Arial", 12)).pack(anchor="w", pady=5)
    
    fullscreen_var = tk.BooleanVar(value=current_settings.get("fullscreen", False))
    tk.Checkbutton(settings_frame, text="🖥️ 全屏启动", variable=fullscreen_var,
                  bg="#1E1E1E", fg="#FFFFFF", selectcolor="#2D2D2D",
                  font=("Arial", 12)).pack(anchor="w", pady=5)
    
    renderer_var = tk.StringVar(value=current_settings.get("renderer", "auto"))
    tk.Label(settings_frame, text="🎮 渲染器:", bg="#1E1E1E", fg="#FFFFFF",
            font=("Arial", 12)).pack(anchor="w", pady=(10, 0))
    renderer_options = ["auto", "opengl", "dx11", "dx12", "vulkan"]
    renderer_menu = tk.OptionMenu(settings_frame, renderer_var, *renderer_options)
    renderer_menu.config(bg="#3C3C3C", fg="#FFFFFF", font=("Arial", 10))
    renderer_menu.pack(anchor="w", pady=5)
    
    tk.Label(settings_frame, text="📏 渲染距离:", bg="#1E1E1E", fg="#FFFFFF",
            font=("Arial", 12)).pack(anchor="w", pady=(10, 0))
    render_distance_var = tk.IntVar(value=current_settings.get("render_distance_horizontal", 24))
    render_distance_scale = tk.Scale(settings_frame, from_=4, to=16, orient="horizontal",
                                    variable=render_distance_var, bg="#1E1E1E", fg="#FFFFFF",
                                    length=200, troughcolor="#3C3C3C")
    render_distance_scale.pack(anchor="w", pady=5)
    
    tk.Label(settings_frame, text="👁️ 视野角度:", bg="#1E1E1E", fg="#FFFFFF",
            font=("Arial", 12)).pack(anchor="w", pady=(10, 0))
    view_angle_var = tk.IntVar(value=current_settings.get("view_angle", 80))
    view_angle_scale = tk.Scale(settings_frame, from_=30, to=120, orient="horizontal",
                               variable=view_angle_var, bg="#1E1E1E", fg="#FFFFFF",
                               length=200, troughcolor="#3C3C3C")
    view_angle_scale.pack(anchor="w", pady=5)
    
    tk.Label(settings_frame, text="⚡ 最大FPS:", bg="#1E1E1E", fg="#FFFFFF",
            font=("Arial", 12)).pack(anchor="w", pady=(10, 0))
    fps_var = tk.IntVar(value=current_settings.get("max_fps", 60))
    fps_scale = tk.Scale(settings_frame, from_=30, to=120, orient="horizontal",
                        variable=fps_var, bg="#1E1E1E", fg="#FFFFFF",
                        length=200, troughcolor="#3C3C3C")
    fps_scale.pack(anchor="w", pady=5)
    
    def save_settings_and_close():
        settings = {
            "music_enabled": music_var.get(),
            "fullscreen": fullscreen_var.get(),
            "renderer": renderer_var.get(),
            "render_distance_horizontal": render_distance_var.get(),
            "view_angle": view_angle_var.get(),
            "max_fps": fps_var.get(),
        }
        save_shared_settings(settings)
        settings_window.destroy()
        messagebox.showinfo("成功", "设置已保存！")
    
    save_btn = tk.Button(settings_window, text="💾 保存设置", command=save_settings_and_close,
                        bg="#4CAF50", fg="#FFFFFF", font=("Arial", 12, "bold"),
                        padx=30, pady=10, cursor="hand2")
    save_btn.pack(pady=20)

def open_minecraft_website():
    webbrowser.open("https://www.minecraft.net/")

def check_for_updates():
    messagebox.showinfo("检查更新", "当前已是最新版本！\n版本: v1.0.0")

def toggle_music():
    global music_enabled
    music_enabled = not music_enabled
    if music_enabled:
        start_background_music()
        messagebox.showinfo("音乐", "🎵 背景音乐已开启")
    else:
        stop_background_music()
        messagebox.showinfo("音乐", "🔇 背景音乐已关闭")

# ========== 平滑闪烁文字 ==========
class SmoothBlinkingText:
    def __init__(self, label, frequency_hz=2.0, min_scale=0.85, max_scale=1.15):
        self.label = label
        self.frequency = frequency_hz
        self.min_scale = min_scale
        self.max_scale = max_scale
        self.animating = False
        self._after_id = None
        self._start_time = None
        self._original_text = label.cget("text")
        self._original_font = label.cget("font")
        self._original_fg = label.cget("fg")
        self._base_size = self._get_font_size()
        self._base_font_family = self._get_font_family()
        self._font_cache = {}
        self.colors = ["#FFFB00", "#FFD700", "#FFA500", "#FFB800", "#FFD700", "#FFFB00"]
    
    def _get_font_size(self):
        font = self._original_font
        if isinstance(font, tuple) and len(font) > 1:
            return font[1]
        return 14
    
    def _get_font_family(self):
        font = self._original_font
        if isinstance(font, tuple) and len(font) > 0:
            return font[0]
        return "Arial"
    
    def _get_font_at_scale(self, scale):
        size = int(self._base_size * scale)
        cache_key = (self._base_font_family, size)
        if cache_key not in self._font_cache:
            font = tk.font.Font(family=self._base_font_family, size=size, weight="normal", slant="italic")
            self._font_cache[cache_key] = font
        return self._font_cache[cache_key]
    
    def start_animation(self):
        if self.animating:
            return
        self.animating = True
        self._start_time = time.time()
        self._update_animation()
    
    def stop_animation(self):
        if self._after_id:
            self.label.after_cancel(self._after_id)
            self._after_id = None
        self.animating = False
        self.label.config(
            text=self._original_text,
            font=self._original_font,
            fg=self._original_fg
        )
    
    def _update_animation(self):
        if not self.animating:
            return
        try:
            current_time = time.time()
            elapsed = current_time - self._start_time
            period = 1.0 / self.frequency
            progress = (elapsed % period) / period
            sin_value = math.sin(progress * 2 * math.pi)
            t_value = (sin_value + 1) / 2
            scale = self.min_scale + t_value * (self.max_scale - self.min_scale)
            new_font = self._get_font_at_scale(scale)
            self.label.config(font=new_font)
            color_idx = int(t_value * (len(self.colors) - 1))
            self.label.config(fg=self.colors[color_idx])
            self._after_id = self.label.after(16, self._update_animation)
        except tk.TclError:
            self.animating = False
        except Exception as e:
            print(f"动画更新错误: {e}")
            self.animating = False

# ========== 创建主窗口 ==========
root = tk.Tk()
root.title("Minecraft Launcher")
root.geometry("1000x600")
root.resizable(False, False)

def on_closing():
    global blinking_splash
    if blinking_splash:
        blinking_splash.stop_animation()
    stop_background_music()
    root.destroy()
    sys.exit(0)

root.protocol("WM_DELETE_WINDOW", on_closing)
center_window(root, 1000, 600)

icon_path = os.path.join(TERRAIN_DIR, "10816359_Icon_64x64.ico")
if os.path.exists(icon_path):
    try:
        root.iconbitmap(icon_path)
    except:
        print("无法设置窗口图标")

# 随机选择背景图片
icon_list = ["26.3.png", "26.1.png", "1.16.png", "1.19.png", "1.17.png",
             "万圣节.png", "Bedrock.png", "1.18.png", "1.20.4.png",
             "26.2.png", "a.jpg", "b.jpg", "c.jpg", "d.jpg", "e.jpg",
             "water.png", "苍园觉醒.png", "春意盎然.png", "村庄与掠夺.png",
             "棘巧试炼.png", "群骑纷争.png", "圣诞节.png", "铜器时代.png",
             "追逐天空.png", "追逐云端.png", "足迹与故事.png", "24w14potato.png",
             "在沼泽中的Abandoned Camp.png","斑驳森林中的Poplar Tree.png",
             "Sunny在斑驳森林中放置杨木木板.png",
             "Bedrock2.png","Biome_preview.png","Pale_Garden.png","群骑纷争.png",
             "Wooded_Badlands.png","Badlands.png","Deep_Dark_Light.png","Jagged_Peaks.png",
             "new-article-hero-image.webp","unknown_server.png","dennis.png",
             "unpacked.png"]
n = icon_list[r.randint(0, len(icon_list)-1)]
print(f"背景图片: {n}")

image_path = os.path.join(TERRAIN_DIR, n)
if os.path.exists(image_path):
    try:
        original_image = Image.open(image_path)
        image = original_image.resize((1000, 600), Image.Resampling.LANCZOS)
        bg_image = ImageTk.PhotoImage(image)
        bg_label = tk.Label(root, image=bg_image)
        bg_label.place(x=0, y=0, relwidth=1, relheight=1)
        bg_label.image = bg_image
    except Exception as e:
        print(f"加载背景图片时出错: {e}")
        root.configure(bg="black")
else:
    print(f"背景图片不存在: {image_path}")
    root.configure(bg="black")

# 菜单栏
menu_bar = tk.Menu(root)
root.config(menu=menu_bar)

file_menu = tk.Menu(menu_bar, tearoff=0)
menu_bar.add_cascade(label="文件", menu=file_menu)
file_menu.add_command(label="启动游戏", command=show_world_manager)
file_menu.add_command(label="世界管理", command=show_world_manager)
file_menu.add_separator()
file_menu.add_command(label="退出", command=on_closing)

settings_menu = tk.Menu(menu_bar, tearoff=0)
menu_bar.add_cascade(label="设置", menu=settings_menu)
settings_menu.add_command(label="游戏设置", command=show_settings)
settings_menu.add_checkbutton(label="背景音乐", command=toggle_music, onvalue=True, offvalue=False)
settings_menu.add_separator()
settings_menu.add_command(label="检查更新", command=check_for_updates)

help_menu = tk.Menu(menu_bar, tearoff=0)
menu_bar.add_cascade(label="帮助", menu=help_menu)
help_menu.add_command(label="Minecraft官网", command=open_minecraft_website)
help_menu.add_separator()
help_menu.add_command(label="关于", command=lambda: messagebox.showinfo("关于", 
                      "Minecraft Python Edition Launcher\n版本: v1.0.0\n\n基于Ursina引擎开发\n© 2024 Mojang Studios"))

# 中心按钮
center_frame = tk.Frame(root, bg="#000000")
center_frame.place(relx=0.5, rely=0.5, anchor="center")

title_label = tk.Label(
    center_frame,
    text="MINECRAFT",
    font=("Minecraft", 40, "bold") if "Minecraft" in tk.font.families() else ("Arial", 40, "bold"),
    bg="#000000",
    fg="#FFFFFF"
)
title_label.pack(pady=(0, 5))

subtitle_label = tk.Label(
    center_frame,
    text=splash_texts[r.randint(0, len(splash_texts)-1)],
    font=("Arial", 14, "italic"),
    bg="#000000",
    fg="#FFFB00"
)
subtitle_label.pack(pady=(0, 30))

blinking_splash = SmoothBlinkingText(
    subtitle_label, 
    frequency_hz=2.0,
    min_scale=0.85,
    max_scale=1.15
)
blinking_splash.start_animation()

# 按钮
singleplayer_btn = create_mc_button(center_frame, "单人游戏", start_game2, 16, "开始单人游戏")
singleplayer_btn.pack(pady=5)

settings_btn = create_mc_button(center_frame, "设置", show_settings, 14, "游戏设置")
settings_btn.pack(pady=5)

restart_btn = create_mc_button(center_frame, "重新启动", restart_launcher, 14, "重新启动启动器")
restart_btn.pack(pady=5)

quit_btn = create_mc_button(center_frame, "退出游戏", on_closing, 14, "退出Minecraft")
quit_btn.pack(pady=5)

# 状态栏
status_bar_frame = tk.Frame(root, bg="#000000", bd=0)
status_bar_frame.place(relx=0, rely=1, relwidth=1, anchor="sw", y=-5)

separator = tk.Frame(status_bar_frame, bg="#FFFB00", height=2)
separator.pack(fill="x", padx=20, pady=(0, 5))

status_content = tk.Frame(status_bar_frame, bg="#000000")
status_content.pack(fill="x", padx=20)

version_text = tk.Label(
    status_content,
    text="⚡ Minecraft Python Edition",
    font=("Arial", 9, "bold"),
    bg="#000000",
    fg="#AAAAAA"
)
version_text.pack(side="left", padx=5)

sep_dot = tk.Label(
    status_content,
    text="•",
    font=("Arial", 10),
    bg="#000000",
    fg="#FFFB00"
)
sep_dot.pack(side="left", padx=5)

build_text = tk.Label(
    status_content,
    text=f"Build #{datetime.now().year}.{datetime.now().month:02d}",
    font=("Arial", 9),
    bg="#000000",
    fg="#888888"
)
build_text.pack(side="left", padx=5)

worlds = get_pkl_worlds()
world_count_text = tk.Label(
    status_content,
    text=f"🌍 世界: {len(worlds)}",
    font=("Arial", 9),
    bg="#000000",
    fg="#88FF88"
)
world_count_text.pack(side="left", padx=10)

music_status_frame = tk.Frame(status_content, bg="#000000")
music_status_frame.pack(side="right", padx=5)

music_icon = tk.Label(
    music_status_frame,
    text="🎵",
    font=("Arial", 10),
    bg="#000000",
    fg="#44FF44"
)
music_icon.pack(side="left", padx=(0, 3))

music_text = tk.Label(
    music_status_frame,
    text="背景音乐播放中",
    font=("Arial", 9),
    bg="#000000",
    fg="#44FF44"
)
music_text.pack(side="left")

music_notes = ["♪", "♫", "♩", "♬"]
note_index = 0

def animate_music_note():
    global note_index
    if hasattr(root, '_is_alive') and root.winfo_exists():
        try:
            note_index = (note_index + 1) % len(music_notes)
            if music_text.cget("text") == "背景音乐播放中":
                music_icon.config(text=f"🎵 {music_notes[note_index]}")
            root.after(500, animate_music_note)
        except:
            pass

animate_music_note()

fps_frame = tk.Frame(status_content, bg="#000000")
fps_frame.pack(side="right", padx=15)

fps_value = tk.Label(
    fps_frame,
    text="60",
    font=("Arial", 9, "bold"),
    bg="#000000",
    fg="#FFFF00"
)
fps_value.pack(side="right")

fps_label = tk.Label(
    fps_frame,
    text="FPS: ",
    font=("Arial", 9),
    bg="#000000",
    fg="#888888"
)
fps_label.pack(side="right")

def update_fps_display():
    if hasattr(root, '_is_alive') and root.winfo_exists():
        try:
            fps = r.randint(58, 62)
            fps_value.config(text=str(fps))
            if fps >= 60:
                fps_value.config(fg="#44FF44")
            elif fps >= 30:
                fps_value.config(fg="#FFFF00")
            else:
                fps_value.config(fg="#FF4444")
        except:
            pass
        root.after(1000, update_fps_display)

update_fps_display()

copyright_text = tk.Label(
    status_content,
    text="© Mojang Studios",
    font=("Arial", 8),
    bg="#000000",
    fg="#666666"
)
copyright_text.pack(side="right", padx=10)

extra_status = tk.Label(
    root,
    text="✨ 按 F3 查看调试信息 | 按 ESC 退出 ✨",
    font=("Arial", 8),
    bg="#000000",
    fg="#666666"
)
extra_status.place(relx=1, rely=0.98, anchor="se", x=-10)

# 启动背景音乐
start_background_music()

# 运行主循环
root._is_alive = True
try:
    root.mainloop()
except:
    pass

# 清理
stop_background_music()
if 'blinking_splash' in dir():
    blinking_splash.stop_animation()
