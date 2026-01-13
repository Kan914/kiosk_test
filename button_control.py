from PIL import Image, ImageTk
import tkinter as tk

# def create_image_button(parent, image_normal_path, image_selected_path, command=None, pack=True):
#     image_normal = ImageTk.PhotoImage(Image.open(image_normal_path))
#     image_selected = ImageTk.PhotoImage(Image.open(image_selected_path))

#     button = tk.Label(parent, image=image_normal, bd=0, bg=parent['bg'])
#     button.image_normal = image_normal
#     button.image_selected = image_selected
#     button.selected = False

#     def on_click(event=None):
#         # Only process if not already selected
#         if not button.selected:
#             # Deselect all other buttons in parent
#             for child in parent.winfo_children():
#                 if hasattr(child, 'deselect'):
#                     child.deselect()
            
#             # Select current button
#             button.selected = True
#             button.config(image=button.image_selected)
            
#             if callable(command):
#                 command(True)  # Pass True to indicate selection
    
#     button.deselect = lambda: (
#         setattr(button, 'selected', False),
#         button.config(image=button.image_normal)
#     )

#     button.bind("<Button-1>", on_click)
    
#     if pack:
#         button.pack()
    
#     return button

def create_image_button(canvas, x, y, image_normal_path, image_selected_path, command=None):
    # Load images
    image_normal = ImageTk.PhotoImage(Image.open(image_normal_path))
    image_selected = ImageTk.PhotoImage(Image.open(image_selected_path))

    # Create label as the "button"
    button = tk.Label(canvas, image=image_normal,highlightthickness=0, bd=0, bg="#1B441C")
    button.image_normal = image_normal
    button.image_selected = image_selected
    button.selected = False

    # Keep track of all buttons on this canvas
    if not hasattr(canvas, "_image_buttons"):
        canvas._image_buttons = []

    canvas._image_buttons.append(button)

    def deselect():
        button.selected = False
        button.config(image=button.image_normal)

    def on_click(event=None):
        if not button.selected:
            # Deselect all other buttons on this canvas
            for other_btn in canvas._image_buttons:
                if other_btn is not button:
                    other_btn.deselect()

            # Select this button
            button.selected = True
            button.config(image=button.image_selected)

            if callable(command):
                command(True)

    # Bind click event and assign deselect function
    button.bind("<Button-1>", on_click)
    button.deselect = deselect

    # Place on canvas at (x, y)
    canvas.create_window(x, y, window=button, anchor='center')

    return button

def create_three_state_button(canvas, x, y,
                               img_disabled_path, img_normal_path, img_pressed_path,
                               command=None):
    # Load images
    img_disabled = ImageTk.PhotoImage(Image.open(img_disabled_path))
    img_normal = ImageTk.PhotoImage(Image.open(img_normal_path))
    img_pressed = ImageTk.PhotoImage(Image.open(img_pressed_path))

    # Create label as "button"
    button = tk.Label(canvas, image=img_disabled,highlightthickness=0, bd=0, bg="#1B441C")
    button.img_disabled = img_disabled
    button.img_normal = img_normal
    button.img_pressed = img_pressed
    button.state = "disabled"  # 'disabled', 'normal', 'pressed'

    # Keep track of all buttons for mutual exclusion
    if not hasattr(canvas, "_three_state_buttons"):
        canvas._three_state_buttons = []
    canvas._three_state_buttons.append(button)

    def deselect():
        if button.state != "disabled":
            button.state = "normal"
            button.config(image=button.img_normal)

    def enable():
        button.state = "normal"
        button.config(image=button.img_normal)

    def disable():
        button.state = "disabled"
        button.config(image=button.img_disabled)

    def on_click(event=None):
        if button.state == "normal":
            # Deselect all other buttons
            for other_btn in canvas._three_state_buttons:
                if other_btn is not button:
                    other_btn.deselect()

            button.state = "pressed"
            button.config(image=button.img_pressed)

            if callable(command):
                command(button)

    # Assign helper methods to the button
    button.enable = enable
    button.disable = disable
    button.deselect = deselect

    # Bind click
    button.bind("<Button-1>", on_click)

    # Place on canvas
    canvas.create_window(x, y, window=button, anchor='center')

    return button



def create_two_state_button(canvas, x, y,
                            img_disabled_path, img_enabled_path,bg,
                            command=None):
    # Load images
    img_disabled = ImageTk.PhotoImage(Image.open(img_disabled_path))
    img_enabled = ImageTk.PhotoImage(Image.open(img_enabled_path))

    # Create label as "button"
    button = tk.Label(canvas, image=img_disabled, highlightthickness=0, bd=0, bg=bg)
    button.img_disabled = img_disabled
    button.img_enabled = img_enabled
    button.state = "disabled"  # 'disabled' or 'enabled'

    def enable():
        button.state = "enabled"
        button.config(image=button.img_enabled)

    def disable():
        button.state = "disabled"
        button.config(image=button.img_disabled)

    def on_click(event=None):
        if button.state == "enabled" and callable(command):
            command()

    # Assign helper methods to the button
    button.enable = enable
    button.disable = disable

    # Bind click
    button.bind("<Button-1>", on_click)

    # Place on canvas
    canvas.create_window(x, y, window=button, anchor='center')

    return button