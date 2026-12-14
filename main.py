from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.popup import Popup
from kivy.core.window import Window
import os, io, math
from PIL import Image, ImageFilter

# Try to import Android storage, fallback to local for testing
try:
    from android.storage import primary_external_storage_path
    ANDROID = True
except ImportError:
    ANDROID = False

def _flatten(img):
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.split()[-1])
        return bg
    if img.mode != "RGB": return img.convert("RGB")
    return img

def _encode(img, fmt, quality=85):
    buf = io.BytesIO()
    if fmt == "JPEG":
        _flatten(img).save(buf, "JPEG", quality=quality)
    else:
        img.save(buf, "PNG")
    return buf.getvalue()

def force_exact_size(img, target, fmt="JPEG"):
    baseline = _encode(img, fmt, 85)
    if not baseline: return baseline
    scale = math.sqrt(target / len(baseline))
    w, h = img.size
    new_w, new_h = max(50, min(int(w * scale), 20000)), max(50, min(int(h * scale), 20000))
    work = img.resize((new_w, new_h), Image.LANCZOS)
    
    lo, hi, best = 10, 95, None
    while lo <= hi:
        mid = (lo + hi) // 2
        data = _encode(work, fmt, mid)
        if len(data) <= target:
            best = (data, mid)
            lo = mid + 1
        else:
            hi = mid - 1
    return best[0] if best else baseline

class PixelForgeApp(App):
    def build(self):
        Window.clearcolor = (0.1, 0.1, 0.1, 1)
        self.layout = BoxLayout(orientation='vertical', padding=30, spacing=20)
        
        self.title_label = Label(text="⚡ PixelForge Mobile", font_size='28sp', size_hint_y=None, height=60)
        self.layout.add_widget(self.title_label)
        
        self.file_label = Label(text="No image selected", size_hint_y=None, height=40)
        self.layout.add_widget(self.file_label)
        
        btn_pick = Button(text="📁 Select Image", size_hint_y=None, height=60, background_color=(0.2, 0.5, 0.8, 1))
        btn_pick.bind(on_release=self.show_file_chooser)
        self.layout.add_widget(btn_pick)
        
        self.size_input = TextInput(text='100', hint_text='Target Size (KB)', input_filter='float', multiline=False, size_hint_y=None, height=60)
        self.layout.add_widget(self.size_input)
        
        btn_process = Button(text="⚡ PROCESS & SAVE", size_hint_y=None, height=70, background_color=(0.1, 0.7, 0.3, 1))
        btn_process.bind(on_release=self.process_image)
        self.layout.add_widget(btn_process)
        
        self.status_label = Label(text="Ready.", size_hint_y=None, height=50)
        self.layout.add_widget(self.status_label)
        
        self.selected_file = None
        return self.layout

    def show_file_chooser(self, instance):
        content = BoxLayout(orientation='vertical')
        filechooser = FileChooserListView(filters=['*.png', '*.jpg', '*.jpeg'])
        content.add_widget(filechooser)
        
        btn_layout = BoxLayout(size_hint_y=None, height=50)
        btn_select = Button(text="Select")
        btn_cancel = Button(text="Cancel")
        btn_layout.add_widget(btn_select)
        btn_layout.add_widget(btn_cancel)
        content.add_widget(btn_layout)
        
        popup = Popup(title="Select an Image", content=content, size_hint=(0.95, 0.95))
        
        def select_file(instance):
            if filechooser.selection:
                self.selected_file = filechooser.selection[0]
                self.file_label.text = os.path.basename(self.selected_file)
            popup.dismiss()
            
        btn_select.bind(on_release=select_file)
        btn_cancel.bind(on_release=popup.dismiss)
        popup.open()

    def process_image(self, instance):
        if not self.selected_file:
            self.status_label.text = "Please select an image first!"
            return
        
        try:
            target_kb = float(self.size_input.text)
            target_bytes = int(target_kb * 1024)
            self.status_label.text = "Processing..."
            
            with Image.open(self.selected_file) as im:
                im.load()
                img = im.copy()
            
            img = img.filter(ImageFilter.UnsharpMask(radius=1.0, percent=120, threshold=5))
            data = force_exact_size(img, target_bytes, "JPEG")
            
            if ANDROID:
                download_dir = os.path.join(primary_external_storage_path(), "Download")
            else:
                download_dir = os.path.dirname(self.selected_file)
                
            filename = "PixelForge_" + os.path.basename(self.selected_file).rsplit('.', 1)[0] + ".jpg"
            out_path = os.path.join(download_dir, filename)
                
            with open(out_path, "wb") as f:
                f.write(data)
                
            self.status_label.text = f"✅ Saved to Downloads!\nSize: {len(data)/1024:.0f} KB"
            
        except Exception as e:
            self.status_label.text = f"❌ Error: {str(e)}"

if __name__ == '__main__':
    PixelForgeApp().run()