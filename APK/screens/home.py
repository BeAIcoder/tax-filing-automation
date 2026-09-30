from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.uix.anchorlayout import AnchorLayout
from kivy.metrics import dp, sp
from kivy.utils import platform
import os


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


class HomeScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._build_ui()

    def _build_ui(self):
        root = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(8))

        header = Label(
            text="税金底稿自动填报系统",
            font_size=sp(22),
            bold=True,
            color=(0.149, 0.388, 0.922, 1),
            size_hint_y=0.1,
            font_name=FONT_NAME,
        )
        root.add_widget(header)

        scroll = ScrollView(size_hint_y=0.75)
        intro_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(6))
        intro_box.bind(minimum_height=intro_box.setter("height"))

        intro_text = (
            "本系统帮助企业快速、准确地完成税务底稿填报工作。\n\n"
            "【主要功能】\n"
            "• 自动计算增值税、企业所得税、附加税、印花税、残保金\n"
            "• 自动处理业务招待费、广告费、职工福利费等8项纳税调整\n"
            "• 生成标准税务底稿Excel文件和详细的纳税调整报告\n\n"
            "【计算流程】\n"
            "1. 读取财务数据 → 自动清洗和字段映射\n"
            "2. 计算增值税 → 销项税额 - 进项税额\n"
            "3. 计算附加税 → 城建税 + 教育费附加 + 地方教育附加\n"
            "4. 计算企业所得税 → 一般25% / 高新15% / 小微分档\n"
            "5. 计算纳税调整 → 招待费、广告费、福利费等\n"
            "6. 计算残保金 → (职工人数×1.5% - 残疾人数) × 年均工资\n"
            "7. 填充底稿模板 → 生成Excel底稿和调整报告\n\n"
            "【使用步骤】\n"
            "1. 文件输入 → 上传财务数据Excel\n"
            "2. 参数配置 → 设置税率等参数（可选）\n"
            "3. 计算处理 → 开始自动计算\n"
            "4. 结果查看 → 查看和导出结果"
        )

        intro_label = Label(
            text=intro_text,
            font_size=sp(14),
            halign="left",
            valign="top",
            text_size=(None, None),
            size_hint_y=None,
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        intro_label.bind(
            width=lambda *a: intro_label.setter("text_size")(intro_label, (intro_label.width, None)),
            texture_size=lambda *a: intro_label.setter("height")(intro_label, intro_label.texture_size[1]),
        )
        intro_box.add_widget(intro_label)
        scroll.add_widget(intro_box)
        root.add_widget(scroll)

        anchor = AnchorLayout(size_hint_y=0.15, anchor_x="center", anchor_y="top")
        start_btn = Button(
            text="快速开始",
            font_size=sp(18),
            size_hint=(0.6, 0.55),
            background_color=(0.149, 0.388, 0.922, 1),
            color=(1, 1, 1, 1),
            font_name=FONT_NAME,
        )
        start_btn.bind(on_release=self._go_input)
        anchor.add_widget(start_btn)
        root.add_widget(anchor)

        self.add_widget(root)

    def _go_input(self, instance):
        self.manager.current = "input"
