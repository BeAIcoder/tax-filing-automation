from kivy.app import App
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.core.window import Window
from kivy.core.text import LabelBase
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.utils import platform
from kivy.resources import resource_add_path
import os

from screens.home import HomeScreen
from screens.input_screen import InputScreen
from screens.config_screen import ConfigScreen
from screens.process_screen import ProcessScreen
from screens.result_screen import ResultScreen


class TaxScreenManager(ScreenManager):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.app_data = {}
        self.add_widget(HomeScreen(name="home"))
        self.add_widget(InputScreen(name="input"))
        self.add_widget(ConfigScreen(name="config"))
        self.add_widget(ProcessScreen(name="process"))
        self.add_widget(ResultScreen(name="result"))

    def set_data(self, key, value):
        self.app_data[key] = value

    def get_data(self, key, default=None):
        return self.app_data.get(key, default)


class TaxApp(App):
    title = "税金底稿自动填报"
    sm = None

    def build(self):
        Window.clearcolor = (0.953, 0.957, 0.961, 1)
        
        font_path = self._get_font_path()
        if font_path and os.path.exists(font_path):
            LabelBase.register(name='ChineseFont', fn_regular=font_path)
        
        self.sm = TaxScreenManager()
        self.sm.current = "home"
        return self.sm
    
    def _get_font_path(self):
        if platform == 'android':
            app_dir = os.path.dirname(os.path.abspath(__file__))
            font_path = os.path.join(os.path.dirname(app_dir), 'assets', 'fonts', 'msyh.ttc')
            if os.path.exists(font_path):
                return font_path
            return '/system/fonts/DroidSansFallback.ttf'
        elif platform == 'win':
            return os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'msyh.ttc')
        else:
            app_dir = os.path.dirname(os.path.abspath(__file__))
            font_path = os.path.join(os.path.dirname(app_dir), 'assets', 'fonts', 'msyh.ttc')
            if os.path.exists(font_path):
                return font_path
            return None

    def on_pause(self):
        return True

    def on_resume(self):
        pass


if __name__ == "__main__":
    TaxApp().run()
