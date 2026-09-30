import json
import os

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.textinput import TextInput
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


_RATE_DISPLAY_MAP = [
    ("增值税（一般纳税人）", ("tax_rates", "vat", "rates", "general"), "标准税率"),
    ("增值税（小规模纳税人）", ("tax_rates", "vat", "rates", "simplified"), "征收率"),
    ("企业所得税（一般企业）", ("tax_rates", "income_tax", "rates", "standard"), "标准税率"),
    ("企业所得税（小微≤100万）", ("tax_rates", "income_tax", "rates", "small_micro", "tier1", "rate"), "实际税负"),
    ("企业所得税（小微100-300万）", ("tax_rates", "income_tax", "rates", "small_micro", "tier2", "rate"), "实际税负"),
    ("城市维护建设税（市区）", ("tax_rates", "surcharges", "rates", "urban_construction", "city"), "增值税额×该率"),
    ("城市维护建设税（县镇）", ("tax_rates", "surcharges", "rates", "urban_construction", "county"), "增值税额×该率"),
    ("城市维护建设税（其他）", ("tax_rates", "surcharges", "rates", "urban_construction", "town"), "增值税额×该率"),
    ("教育费附加", ("tax_rates", "surcharges", "rates", "education_surcharge"), "增值税额×该率"),
    ("地方教育附加", ("tax_rates", "surcharges", "rates", "local_education_surcharge"), "增值税额×该率"),
    ("业务招待费扣除比例 1", ("deduction_limits", "limits", "entertainment_expense", "rate1"), "实际发生额×该比例"),
    ("业务招待费扣除比例 2", ("deduction_limits", "limits", "entertainment_expense", "rate2"), "营业收入×该比例"),
    ("广告费扣除比例", ("deduction_limits", "limits", "advertising_expense", "rate"), "营业收入×该比例"),
    ("职工福利费扣除比例", ("deduction_limits", "limits", "welfare_expense", "rate"), "工资总额×该比例"),
    ("工会经费扣除比例", ("deduction_limits", "limits", "union_expense", "rate"), "工资总额×该比例"),
    ("职工教育经费扣除比例", ("deduction_limits", "limits", "education_expense", "rate"), "工资总额×该比例"),
    ("捐赠支出扣除比例", ("deduction_limits", "limits", "donation_expense", "rate"), "利润总额×该比例"),
    ("研发费用加计扣除", ("deduction_limits", "limits", "rd_deduction", "rate"), "实际发生额×该比例"),
    ("印花税 - 购销合同", ("tax_rates", "stamp_duty", "rates", "purchase_sale"), "合同金额×该率"),
    ("印花税 - 加工承揽合同", ("tax_rates", "stamp_duty", "rates", "processing"), "合同金额×该率"),
    ("印花税 - 建设工程合同", ("tax_rates", "stamp_duty", "rates", "construction"), "合同金额×该率"),
    ("印花税 - 财产租赁合同", ("tax_rates", "stamp_duty", "rates", "lease"), "合同金额×该率"),
    ("印花税 - 借款合同", ("tax_rates", "stamp_duty", "rates", "loan"), "借款金额×该率"),
]


def _resolve_config_value(config_data, path_tuple):
    node = config_data
    for key in path_tuple:
        node = node[key]
    return node


def _format_rate(rate_value):
    if rate_value >= 1:
        return f"{rate_value:.0%}"
    if rate_value >= 0.01:
        return f"{rate_value:.2%}"
    if rate_value >= 0.001:
        return f"{rate_value:.3%}"
    return f"{rate_value:.4%}"


class ConfigScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.config_data = {}
        self.rate_edits = {}
        self._build_ui()

    def _build_ui(self):
        root = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))

        header = Label(
            text="参数配置",
            font_size=sp(20),
            bold=True,
            color=(0.149, 0.388, 0.922, 1),
            size_hint_y=0.08,
            font_name=FONT_NAME,
        )
        root.add_widget(header)

        company_box = BoxLayout(orientation="vertical", spacing=dp(6), size_hint_y=0.14)

        type_label = Label(
            text="企业类型",
            font_size=sp(14),
            bold=True,
            halign="left",
            valign="middle",
            size_hint_y=0.4,
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        company_box.add_widget(type_label)
        self.company_type_spinner = Spinner(
            text="一般企业",
            values=("一般企业", "小微企业"),
            size_hint_y=0.6,
            font_size=sp(14),
            font_name=FONT_NAME,
        )
        company_box.add_widget(self.company_type_spinner)
        root.add_widget(company_box)

        region_box = BoxLayout(orientation="vertical", spacing=dp(6), size_hint_y=0.14)
        region_label = Label(
            text="所在地区",
            font_size=sp(14),
            bold=True,
            halign="left",
            valign="middle",
            size_hint_y=0.4,
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        region_box.add_widget(region_label)
        self.region_spinner = Spinner(
            text="市区",
            values=("市区", "县镇", "其他"),
            size_hint_y=0.6,
            font_size=sp(14),
            font_name=FONT_NAME,
        )
        region_box.add_widget(self.region_spinner)
        root.add_widget(region_box)

        rate_header = Label(
            text="税率配置（点击数值可编辑）",
            font_size=sp(14),
            bold=True,
            halign="left",
            valign="middle",
            size_hint_y=0.06,
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        root.add_widget(rate_header)

        scroll = ScrollView(size_hint_y=0.42)
        self.rate_grid = GridLayout(
            cols=3,
            size_hint_y=None,
            spacing=dp(2),
            row_default_height=dp(36),
        )
        self.rate_grid.bind(minimum_height=self.rate_grid.setter("height"))
        scroll.add_widget(self.rate_grid)
        root.add_widget(scroll)

        btn_bar = BoxLayout(
            orientation="horizontal",
            spacing=dp(12),
            size_hint_y=0.1,
            padding=(0, dp(8)),
        )
        prev_btn = Button(
            text="上一步",
            font_size=sp(14),
            background_color=(0.82, 0.835, 0.859, 1),
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        prev_btn.bind(on_release=lambda x: self._go("input"))
        btn_bar.add_widget(prev_btn)

        reset_btn = Button(
            text="重置默认",
            font_size=sp(14),
            background_color=(0.82, 0.835, 0.859, 1),
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        reset_btn.bind(on_release=self._reset_config)
        btn_bar.add_widget(reset_btn)

        next_btn = Button(
            text="下一步：开始计算",
            font_size=sp(16),
            background_color=(0.067, 0.725, 0.506, 1),
            color=(1, 1, 1, 1),
            font_name=FONT_NAME,
        )
        next_btn.bind(on_release=self._next_step)
        btn_bar.add_widget(next_btn)
        root.add_widget(btn_bar)

        self.add_widget(root)
        Clock.schedule_once(lambda dt: self._load_config())

    def _load_config(self):
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config", "tax_config.json",
        )
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                self.config_data = json.load(f)
            self._populate_grid()
        except Exception as exc:
            Logger.error("ConfigScreen: 加载配置失败: %s", exc)

    def _populate_grid(self):
        self.rate_grid.clear_widgets()
        self.rate_edits = {}

        for label, path_tuple, note in _RATE_DISPLAY_MAP:
            name_lbl = Label(
                text=label,
                font_size=sp(11),
                halign="left",
                valign="middle",
                text_size=(None, None),
                color=(0.216, 0.259, 0.318, 1),
                size_hint_x=0.45,
                font_name=FONT_NAME,
            )
            try:
                rate_value = _resolve_config_value(self.config_data, path_tuple)
                display = _format_rate(rate_value)
            except (KeyError, TypeError):
                display = "—"
            rate_input = TextInput(
                text=display,
                font_size=sp(12),
                multiline=False,
                size_hint_x=0.25,
                padding=(dp(4), dp(4), dp(4), dp(4)),
                font_name=FONT_NAME,
            )
            self.rate_edits[label] = rate_input
            note_lbl = Label(
                text=note,
                font_size=sp(10),
                halign="left",
                valign="middle",
                text_size=(None, None),
                color=(0.42, 0.447, 0.502, 1),
                size_hint_x=0.3,
                font_name=FONT_NAME,
            )
            self.rate_grid.add_widget(name_lbl)
            self.rate_grid.add_widget(rate_input)
            self.rate_grid.add_widget(note_lbl)

        for extra_label, extra_display in [
            ("残保金 - 征收比例", "1.5%"),
            ("残保金 - 小微企业优惠", "免征"),
        ]:
            self.rate_grid.add_widget(Label(text=extra_label, font_size=sp(11), halign="left", valign="middle", color=(0.216, 0.259, 0.318, 1), size_hint_x=0.45, font_name=FONT_NAME))
            extra_input = TextInput(text=extra_display, font_size=sp(12), multiline=False, size_hint_x=0.25, padding=(dp(4), dp(4), dp(4), dp(4)), font_name=FONT_NAME)
            self.rate_edits[extra_label] = extra_input
            self.rate_grid.add_widget(extra_input)
            self.rate_grid.add_widget(Label(text="", size_hint_x=0.3, font_name=FONT_NAME))

    def _reset_config(self, instance):
        self.company_type_spinner.text = "一般企业"
        self.region_spinner.text = "市区"
        self._populate_grid()

    def _next_step(self, instance):
        self.manager.set_data("company_type", self.company_type_spinner.text)
        self.manager.set_data("region", self.region_spinner.text)

        tax_config = {}
        for label, rate_input in self.rate_edits.items():
            tax_config[label] = rate_input.text.strip()
        self.manager.set_data("tax_config", tax_config)
        self.manager.current = "process"

    def _go(self, screen_name):
        self.manager.current = screen_name


from kivy.clock import Clock
