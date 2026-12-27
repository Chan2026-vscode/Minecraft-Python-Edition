import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import turtle as t
t.bgpic("我的世界/terrain/minecraft.png")
t.speed(0)
t.ht()
t.up()
t.color("white")
t.goto(450,-400)
t.write("©Mojang AB ，请勿二次分发", font=("微软雅黑", 15, "italic"))
screen = t.Screen()
canvas = screen.getcanvas()
canvas.config(cursor="none")
root = canvas.winfo_toplevel()

canvas2 = screen.getcanvas()
root = canvas2.winfo_toplevel()
root.attributes('-fullscreen', True)
t.bgcolor("black")
import time
time.sleep(3)
t.bye()