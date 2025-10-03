from tkinter import *
from tkinter.colorchooser import askcolor
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageDraw, ImageGrab, ImageTk
import io

root = Tk()
root.title("Advanced Digital Whiteboard")
root.geometry("1200x700+50+20")
root.configure(bg="#2b2d31")
root.resizable(True, True)

# -------------------
# Global variables
# -------------------
current_x, current_y = 0, 0
current_color = "#000000"
brush_size = 3
tool_mode = "pen"  # pen, eraser, line, rectangle, circle, text
shape_start_x, shape_start_y = 0, 0
temp_shape = None
history = []
redo_stack = []

# For PIL image saving
pil_image = Image.new("RGB", (1050, 650), "white")
pil_draw = ImageDraw.Draw(pil_image)


# -------------------
# Functions
# -------------------
def locate_xy(work):
    global current_x, current_y, shape_start_x, shape_start_y, temp_shape
    current_x, current_y = work.x, work.y
    shape_start_x, shape_start_y = work.x, work.y

    if tool_mode == "text":
        add_text(work.x, work.y)


def addLine(work):
    global current_x, current_y, temp_shape

    if tool_mode == "pen":
        line = canvas.create_line((current_x, current_y, work.x, work.y),
                                  width=brush_size, fill=current_color,
                                  capstyle=ROUND, smooth=True)
        history.append(line)
        redo_stack.clear()
        # Draw on PIL image
        pil_draw.line([current_x, current_y, work.x, work.y],
                      fill=current_color, width=brush_size)
        current_x, current_y = work.x, work.y

    elif tool_mode == "eraser":
        line = canvas.create_line((current_x, current_y, work.x, work.y),
                                  width=brush_size * 2, fill="white",
                                  capstyle=ROUND, smooth=True)
        history.append(line)
        redo_stack.clear()
        pil_draw.line([current_x, current_y, work.x, work.y],
                      fill="white", width=brush_size * 2)
        current_x, current_y = work.x, work.y

    elif tool_mode in ["line", "rectangle", "circle"]:
        if temp_shape:
            canvas.delete(temp_shape)

        if tool_mode == "line":
            temp_shape = canvas.create_line(shape_start_x, shape_start_y, work.x, work.y,
                                            width=brush_size, fill=current_color)
        elif tool_mode == "rectangle":
            temp_shape = canvas.create_rectangle(shape_start_x, shape_start_y, work.x, work.y,
                                                 outline=current_color, width=brush_size)
        elif tool_mode == "circle":
            temp_shape = canvas.create_oval(shape_start_x, shape_start_y, work.x, work.y,
                                            outline=current_color, width=brush_size)


def release_shape(work):
    global temp_shape
    if tool_mode in ["line", "rectangle", "circle"] and temp_shape:
        history.append(temp_shape)
        redo_stack.clear()

        # Draw on PIL image
        if tool_mode == "line":
            pil_draw.line([shape_start_x, shape_start_y, work.x, work.y],
                          fill=current_color, width=brush_size)
        elif tool_mode == "rectangle":
            pil_draw.rectangle([shape_start_x, shape_start_y, work.x, work.y],
                               outline=current_color, width=brush_size)
        elif tool_mode == "circle":
            pil_draw.ellipse([shape_start_x, shape_start_y, work.x, work.y],
                             outline=current_color, width=brush_size)

        temp_shape = None


def add_text(x, y):
    text = text_entry.get()
    if text:
        txt = canvas.create_text(x, y, text=text, fill=current_color,
                                 font=("Arial", int(brush_size * 4)))
        history.append(txt)
        redo_stack.clear()
        text_entry.delete(0, END)


def show_color(new_color):
    global current_color
    current_color = new_color
    color_display.config(bg=current_color)


def set_tool(new_tool):
    global tool_mode
    tool_mode = new_tool

    # Update button styles
    for btn_name, btn in tool_buttons.items():
        if btn_name == new_tool:
            btn.config(relief=SUNKEN, bg="#5865f2")
        else:
            btn.config(relief=RAISED, bg="#404249")


def clear_canvas():
    global pil_image, pil_draw
    if messagebox.askyesno("Clear Canvas", "Are you sure you want to clear everything?"):
        canvas.delete("all")
        history.clear()
        redo_stack.clear()
        pil_image = Image.new("RGB", (1050, 650), "white")
        pil_draw = ImageDraw.Draw(pil_image)
        display_palette()


def undo():
    if history:
        item = history.pop()
        canvas.delete(item)
        redo_stack.append(item)


def redo():
    if redo_stack:
        item = redo_stack.pop()
        history.append(item)


def choose_custom_color():
    global current_color
    color = askcolor(title="Choose color", initialcolor=current_color)[1]
    if color:
        current_color = color
        color_display.config(bg=current_color)


def update_brush_size(val):
    global brush_size
    brush_size = int(float(val))
    size_label.config(text=f"Size: {brush_size}")


def save_drawing():
    file_path = filedialog.asksaveasfilename(defaultextension=".png",
                                             filetypes=[("PNG files", "*.png"),
                                                        ("JPEG files", "*.jpg"),
                                                        ("All files", "*.*")])
    if file_path:
        # Get canvas coordinates
        x = root.winfo_rootx() + canvas.winfo_x()
        y = root.winfo_rooty() + canvas.winfo_y()
        x1 = x + canvas.winfo_width()
        y1 = y + canvas.winfo_height()

        # Use PIL image instead of screen grab for better quality
        pil_image.save(file_path)
        messagebox.showinfo("Success", f"Drawing saved to {file_path}")


def load_image():
    file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.png *.jpg *.jpeg *.gif *.bmp")])
    if file_path:
        img = Image.open(file_path)
        img = img.resize((1050, 650), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        canvas.create_image(0, 0, image=photo, anchor=NW)
        canvas.image = photo  # Keep a reference


# -------------------
# Top Toolbar
# -------------------
toolbar = Frame(root, bg="#1e1f22", height=60, relief=FLAT)
toolbar.pack(side=TOP, fill=X)

# Tool buttons
tool_buttons = {}

tools_frame = Frame(toolbar, bg="#1e1f22")
tools_frame.pack(side=LEFT, padx=10, pady=10)

tools = [
    ("pen", "✏️ Pen"),
    ("eraser", "🧹 Eraser"),
    ("line", "📏 Line"),
    ("rectangle", "▭ Rectangle"),
    ("circle", "⭕ Circle"),
    ("text", "✍️ Text")
]

for tool_name, tool_label in tools:
    btn = Button(tools_frame, text=tool_label, command=lambda t=tool_name: set_tool(t),
                 bg="#404249", fg="white", font=("Arial", 9, "bold"),
                 relief=RAISED, padx=8, pady=5, bd=1)
    btn.pack(side=LEFT, padx=2)
    tool_buttons[tool_name] = btn

tool_buttons["pen"].config(relief=SUNKEN, bg="#5865f2")

# Brush size slider
size_frame = Frame(toolbar, bg="#1e1f22")
size_frame.pack(side=LEFT, padx=20)

size_label = Label(size_frame, text="Size: 3", bg="#1e1f22", fg="white", font=("Arial", 9))
size_label.pack()

size_slider = Scale(size_frame, from_=1, to=20, orient=HORIZONTAL, command=update_brush_size,
                    bg="#404249", fg="white", troughcolor="#2b2d31", highlightthickness=0,
                    length=150, width=15)
size_slider.set(3)
size_slider.pack()

# Text entry for text tool
text_frame = Frame(toolbar, bg="#1e1f22")
text_frame.pack(side=LEFT, padx=10)

Label(text_frame, text="Text:", bg="#1e1f22", fg="white", font=("Arial", 9)).pack(side=LEFT)
text_entry = Entry(text_frame, width=20, bg="#2b2d31", fg="white", insertbackground="white")
text_entry.pack(side=LEFT, padx=5)

# Action buttons
action_frame = Frame(toolbar, bg="#1e1f22")
action_frame.pack(side=RIGHT, padx=10)

Button(action_frame, text="↶ Undo", command=undo, bg="#404249", fg="white",
       font=("Arial", 9, "bold"), padx=10, pady=5).pack(side=LEFT, padx=2)

Button(action_frame, text="↷ Redo", command=redo, bg="#404249", fg="white",
       font=("Arial", 9, "bold"), padx=10, pady=5).pack(side=LEFT, padx=2)

Button(action_frame, text="💾 Save", command=save_drawing, bg="#3ba55d", fg="white",
       font=("Arial", 9, "bold"), padx=10, pady=5).pack(side=LEFT, padx=2)

Button(action_frame, text="📁 Load", command=load_image, bg="#5865f2", fg="white",
       font=("Arial", 9, "bold"), padx=10, pady=5).pack(side=LEFT, padx=2)

Button(action_frame, text="🗑️ Clear", command=clear_canvas, bg="#ed4245", fg="white",
       font=("Arial", 9, "bold"), padx=10, pady=5).pack(side=LEFT, padx=2)

# -------------------
# Sidebar Frame (colors)
# -------------------
sidebar = Frame(root, bg="#1e1f22", width=120, relief=FLAT)
sidebar.pack(side=LEFT, fill=Y)

# Current color display
Label(sidebar, text="Current Color", bg="#1e1f22", fg="white",
      font=("Arial", 10, "bold")).pack(pady=(10, 5))

color_display = Frame(sidebar, bg=current_color, width=80, height=50, relief=RIDGE, bd=3)
color_display.pack(pady=5)

Button(sidebar, text="🎨 Pick Color", command=choose_custom_color, bg="#5865f2",
       fg="white", font=("Arial", 9, "bold"), padx=10, pady=5).pack(pady=10)

# Color palette
Label(sidebar, text="Color Palette", bg="#1e1f22", fg="white",
      font=("Arial", 10, "bold")).pack(pady=(10, 5))

colors = Canvas(sidebar, bg="#2b2d31", width=90, height=400, bd=0,
                highlightthickness=0, relief=FLAT)
colors.pack(pady=5)


def display_palette():
    colors.delete("all")
    color_options = [
        "#000000", "#FFFFFF", "#FF0000", "#00FF00", "#0000FF",
        "#FFFF00", "#FF00FF", "#00FFFF", "#FFA500", "#800080",
        "#FFC0CB", "#A52A2A", "#808080", "#FFD700", "#4B0082",
        "#00FF7F", "#FF1493", "#1E90FF", "#32CD32", "#FF6347"
    ]

    x, y = 10, 10
    for c in color_options:
        id = colors.create_rectangle((x, y, x + 30, y + 30), fill=c,
                                     outline="white", width=2)
        colors.tag_bind(id, "<Button-1>", lambda event, col=c: show_color(col))

        x += 35
        if x > 50:
            x = 10
            y += 35


display_palette()

# -------------------
# Main Canvas
# -------------------
canvas_frame = Frame(root, bg="#2b2d31")
canvas_frame.pack(side=RIGHT, fill=BOTH, expand=True, padx=10, pady=10)

canvas = Canvas(canvas_frame, background="white", cursor="crosshair",
                relief=RIDGE, bd=2, highlightthickness=0)
canvas.pack(fill=BOTH, expand=True)

canvas.bind("<Button-1>", locate_xy)
canvas.bind("<B1-Motion>", addLine)
canvas.bind("<ButtonRelease-1>", release_shape)

# Status bar
status_bar = Label(root, text="Ready | Draw freely with your mouse",
                   bg="#1e1f22", fg="white", font=("Arial", 9),
                   anchor=W, relief=FLAT)
status_bar.pack(side=BOTTOM, fill=X)

root.mainloop()