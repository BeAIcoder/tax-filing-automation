import os

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.metrics import dp, sp
from kivy.logger import Logger
from kivy.utils import platform


def get_font_name():
    if platform == 'android':
        font_path = '/system/fonts/DroidSansFallback.ttf'
    elif platform == 'win':
        font_path = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'msyh.ttc')
    else:
        font_path = None
    if font_path and os.path.exists(font_path):
        return font_path
    return None


FONT_NAME = get_font_name()


class InputScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._build_ui()

    def _build_ui(self):
        root = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))

        header = Label(
            text="文件输入",
            font_size=sp(20),
            bold=True,
            color=(0.149, 0.388, 0.922, 1),
            size_hint_y=0.08,
            font_name=FONT_NAME,
        )
        root.add_widget(header)

        form = BoxLayout(orientation="vertical", spacing=dp(12), size_hint_y=0.7)

        form.add_widget(self._make_section_label("财务数据文件（.xlsx）"))
        file_row = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=0.08)
        self.file_path_input = TextInput(
            hint_text="点击右侧按钮选择文件",
            readonly=True,
            multiline=False,
            font_size=sp(14),
            font_name=FONT_NAME,
        )
        file_row.add_widget(self.file_path_input)
        file_browse_btn = Button(
            text="选择",
            size_hint_x=0.25,
            font_size=sp(14),
            background_color=(0.149, 0.388, 0.922, 1),
            color=(1, 1, 1, 1),
            font_name=FONT_NAME,
        )
        file_browse_btn.bind(on_release=self._browse_file)
        file_row.add_widget(file_browse_btn)
        form.add_widget(file_row)

        form.add_widget(self._make_section_label("底稿模板文件（可选）"))
        template_row = BoxLayout(orientation="horizontal", spacing=dp(8), size_hint_y=0.08)
        self.template_input = TextInput(
            hint_text="如不选择，将使用系统默认模板",
            readonly=True,
            multiline=False,
            font_size=sp(14),
            font_name=FONT_NAME,
        )
        template_row.add_widget(self.template_input)
        template_browse_btn = Button(
            text="选择",
            size_hint_x=0.25,
            font_size=sp(14),
            background_color=(0.149, 0.388, 0.922, 1),
            color=(1, 1, 1, 1),
            font_name=FONT_NAME,
        )
        template_browse_btn.bind(on_release=self._browse_template)
        template_row.add_widget(template_browse_btn)
        form.add_widget(template_row)

        form.add_widget(self._make_section_label("文件预览"))
        self.preview_label = Label(
            text="请选择财务数据文件以预览内容...",
            font_size=sp(13),
            halign="left",
            valign="top",
            text_size=(None, None),
            size_hint_y=0.25,
            color=(0.42, 0.447, 0.502, 1),
            font_name=FONT_NAME,
        )
        form.add_widget(self.preview_label)

        root.add_widget(form)

        btn_bar = BoxLayout(
            orientation="horizontal",
            spacing=dp(12),
            size_hint_y=0.1,
            padding=(0, dp(8)),
        )
        prev_btn = Button(
            text="返回首页",
            font_size=sp(14),
            background_color=(0.82, 0.835, 0.859, 1),
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        prev_btn.bind(on_release=lambda x: self._go("home"))
        btn_bar.add_widget(prev_btn)

        next_btn = Button(
            text="下一步：参数配置",
            font_size=sp(16),
            background_color=(0.149, 0.388, 0.922, 1),
            color=(1, 1, 1, 1),
            font_name=FONT_NAME,
        )
        next_btn.bind(on_release=self._next_step)
        btn_bar.add_widget(next_btn)
        root.add_widget(btn_bar)

        self.add_widget(root)

    def _make_section_label(self, text):
        return Label(
            text=text,
            font_size=sp(14),
            bold=True,
            halign="left",
            valign="middle",
            size_hint_y=0.06,
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )

    def _browse_file(self, instance):
        try:
            from plyer import filechooser
            path = filechooser.open_file(
                title="选择财务数据文件",
                filters=[["Excel文件", "*.xlsx", "*.xls"]],
            )
            if path:
                file_path = path[0] if isinstance(path, list) else path
                self.file_path_input.text = file_path
                self.manager.set_data("input_file", file_path)
                self._preview_file(file_path)
        except Exception as exc:
            Logger.warning("InputScreen: 文件选择器不可用: %s", exc)
            self.preview_label.text = "[提示] 文件选择器不可用，请手动输入路径"
            self.file_path_input.text = ""
            self.manager.set_data("input_file", "")

    def _browse_template(self, instance):
        try:
            from plyer import filechooser
            path = filechooser.open_file(
                title="选择底稿模板文件",
                filters=[["Excel文件", "*.xlsx", "*.xls"]],
            )
            if path:
                file_path = path[0] if isinstance(path, list) else path
                self.template_input.text = file_path
                self.manager.set_data("template_file", file_path)
        except Exception as exc:
            Logger.warning("InputScreen: 文件选择器不可用: %s", exc)
            self.template_input.text = ""
            self.manager.set_data("template_file", "")

    def _preview_file(self, file_path):
        try:
            from openpyxl import load_workbook
            wb = load_workbook(file_path, read_only=True)
            names = wb.sheetnames
            preview = f"文件: {os.path.basename(file_path)}\n工作表数量: {len(names)}\n工作表列表:\n"
            for name in names:
                preview += f"  - {name}\n"
            self.preview_label.text = preview
            wb.close()
        except Exception as exc:
            self.preview_label.text = f"[错误] 无法读取文件: {exc}"

    def _next_step(self, instance):
        input_file = self.file_path_input.text.strip()
        if not input_file:
            self.preview_label.text = "[提示] 请先选择财务数据文件"
            return
        if not os.path.exists(input_file):
            self.preview_label.text = f"[错误] 文件不存在: {input_file}"
            return
        self.manager.set_data("input_file", input_file)
        self.manager.current = "config"

    def _go(self, screen_name):
        self.manager.current = screen_name
