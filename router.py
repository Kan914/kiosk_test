from app_state import AppState

class PageRouter:
    def __init__(self, root):
        self.root = root
        self.frames = {}
        self.state = AppState()
    def register(self, name, frame_class):
        frame = frame_class(self.root, self)
        self.frames[name] = frame
        frame.place(x=0, y=0, width=768, height=1024)

    def show(self, name):
         # Show the frame
        self.current_frame = self.frames[name]
        self.current_frame.tkraise()
        
        # Call update if available
        if hasattr(self.current_frame, 'update_display'):
            self.current_frame.update_display()
        
        
        