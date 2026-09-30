import os

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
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


_CARD_TYPES = [
    ("增值税", "vat"),
    ("附加税", "surcharge"),
    ("企业所得税", "income_tax"),
    ("印花税", "stamp_duty"),
    ("残保金", "dpf"),
    ("税金合计", "total"),
]


class ResultScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.tax_summary = {}
        self._card_labels = {}
        self._build_ui()

    def _build_ui(self):
        root = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))

        header = Label(
            text="处理结果",
            font_size=sp(20),
            bold=True,
            color=(0.149, 0.388, 0.922, 1),
            size_hint_y=0.08,
            font_name=FONT_NAME,
        )
        root.add_widget(header)

        summary_label = Label(
            text="税金汇总",
            font_size=sp(14),
            bold=True,
            halign="left",
            valign="middle",
            size_hint_y=0.05,
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        root.add_widget(summary_label)

        card_grid = GridLayout(
            cols=3,
            rows=2,
            size_hint_y=0.35,
            spacing=dp(8),
            padding=dp(4),
        )

        for label_text, key in _CARD_TYPES:
            card = BoxLayout(
                orientation="vertical",
                padding=dp(8),
                spacing=dp(2),
            )
            with card.canvas.before:
                from kivy.graphics import Color, Rectangle
                Color(1, 1, 1, 1)
                self._bg_rect = Rectangle(pos=card.pos, size=card.size)
                card.bind(pos=lambda i, v: setattr(self._bg_rect, "pos", v),
                          size=lambda i, v: setattr(self._bg_rect, "size", v))

            name_label = Label(
                text=label_text,
                font_size=sp(13),
                bold=True,
                color=(0.216, 0.259, 0.318, 1),
                size_hint_y=0.35,
                font_name=FONT_NAME,
            )
            card.add_widget(name_label)

            is_total = key == "total"
            amount_label = Label(
                text="¥0.00",
                font_size=sp(18) if is_total else sp(16),
                bold=True,
                color=(0.067, 0.725, 0.506, 1) if is_total else (0.149, 0.388, 0.922, 1),
                size_hint_y=0.65,
                font_name=FONT_NAME,
            )
            card.add_widget(amount_label)
            self._card_labels[key] = amount_label
            card_grid.add_widget(card)

        root.add_widget(card_grid)

        adj_header = Label(
            text="纳税调整明细",
            font_size=sp(14),
            bold=True,
            halign="left",
            valign="middle",
            size_hint_y=0.05,
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        root.add_widget(adj_header)

        scroll = ScrollView(size_hint_y=0.3)
        self.adj_label = Label(
            text="暂无调整数据",
            font_size=sp(12),
            halign="left",
            valign="top",
            text_size=(None, None),
            size_hint_y=None,
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        self.adj_label.bind(
            width=lambda *a: self.adj_label.setter("text_size")(self.adj_label, (self.adj_label.width, None)),
            texture_size=lambda *a: self.adj_label.setter("height")(self.adj_label, self.adj_label.texture_size[1]),
        )
        scroll.add_widget(self.adj_label)
        root.add_widget(scroll)

        files_header = Label(
            text="输出文件",
            font_size=sp(14),
            bold=True,
            halign="left",
            valign="middle",
            size_hint_y=0.05,
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        root.add_widget(files_header)

        self.files_label = Label(
            text="暂无输出文件",
            font_size=sp(12),
            halign="left",
            valign="top",
            size_hint_y=0.05,
            color=(0.42, 0.447, 0.502, 1),
            font_name=FONT_NAME,
        )
        root.add_widget(self.files_label)

        btn_bar = BoxLayout(
            orientation="horizontal",
            spacing=dp(12),
            size_hint_y=0.1,
            padding=(0, dp(8)),
        )
        prev_btn = Button(
            text="重新处理",
            font_size=sp(14),
            background_color=(0.82, 0.835, 0.859, 1),
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        prev_btn.bind(on_release=lambda x: self._go("input"))
        btn_bar.add_widget(prev_btn)

        share_btn = Button(
            text="分享底稿文件",
            font_size=sp(14),
            background_color=(0.149, 0.388, 0.922, 1),
            color=(1, 1, 1, 1),
            font_name=FONT_NAME,
        )
        share_btn.bind(on_release=self._share_output)
        btn_bar.add_widget(share_btn)
        root.add_widget(btn_bar)

        self.add_widget(root)

    def on_enter(self, *args):
        self._refresh()

    def _refresh(self):
        tax_summary = self.manager.get_data("tax_summary")
        if tax_summary:
            self.tax_summary = tax_summary
            for key, amount_label in self._card_labels.items():
                val = float(tax_summary.get(key, 0))
                amount_label.text = f"¥{val:,.2f}"

        adj_results = self.manager.get_data("adjustment_results")
        if adj_results:
            lines = []
            for adj_type, result in adj_results.items():
                adj_amount = float(result.get("adjustment", result.get("调整金额", 0)) or 0)
                lines.append(f"• {adj_type}: 调整额 ¥{adj_amount:,.2f}")
            self.adj_label.text = "\n".join(lines) if lines else "无调整项目"

        output_files = self.manager.get_data("output_files")
        if output_files:
            file_lines = []
            for f in output_files:
                file_lines.append(f"• {f.get('name', '?')} ({f.get('size', '-')})")
            self.files_label.text = "\n".join(file_lines)

    def _share_output(self, instance):
        output_files = self.manager.get_data("output_files") or []
        if not output_files:
            Logger.info("ResultScreen: 无输出文件可分享")
            return
        excel_path = None
        for f in output_files:
            if f.get("name", "").endswith(".xlsx"):
                excel_path = f.get("path")
                break
        if not excel_path:
            excel_path = output_files[0].get("path")
        if excel_path:
            try:
                from plyer import storagepath
                Logger.info("ResultScreen: 底稿文件路径: %s", excel_path)
            except ImportError:
                Logger.info("ResultScreen: 底稿文件路径: %s", excel_path)

    def _go(self, screen_name):
        self.manager.current = screen_name
