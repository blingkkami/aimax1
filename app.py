import base64
import os
import smtplib
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, timedelta
from email.message import EmailMessage
from io import BytesIO
from typing import Any

import streamlit as st
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


VAT_RATE = 0.1
FONT_REGULAR = r"C:\Windows\Fonts\malgun.ttf"
FONT_BOLD = r"C:\Windows\Fonts\malgunbd.ttf"


@dataclass
class QuoteItem:
    name: str
    description: str
    quantity: int
    weight: float


SOURCE_LINKS = {
    "quai": "https://quai.co.kr/guide/design",
    "soomgo": "https://exsling.tistory.com/1303",
    "mider": "https://media-cdn.linkareer.com/activity_manager/applications/6673",
}


CREATIVE_TEMPLATES: dict[str, dict[str, Any]] = {
    "브랜드/로고 디자인": {
        "delivery": "AI/PDF/PNG 로고 파일",
        "days": 10,
        "market": {
            "summary": "프리랜서 로고 30~100만원, 전문 디자이너 50~300만원, 브랜딩 단가표 400만원",
            "average": 650000,
            "levels": {"기본형": 300000, "표준형": 650000, "고급형": 1750000, "프리미엄": 4000000},
            "source": "쿼이 디자인 견적 가이드, 미더 서비스 단가표",
            "url": SOURCE_LINKS["quai"],
        },
        "items": [
            QuoteItem("브랜드 방향 정리", "브랜드 성격, 고객층, 사용 목적에 맞춘 방향 설정", 1, 0.18),
            QuoteItem("로고 시안 제작", "브랜드 콘셉트에 맞춘 로고 시안 제작", 2, 0.52),
            QuoteItem("수정 및 다듬기", "선택 시안 기준 형태, 색상, 비율 보정", 1, 0.18),
            QuoteItem("최종 파일 패키징", "인쇄와 웹 사용을 위한 파일 형식별 정리", 1, 0.12),
        ],
        "included": [
            "브랜드 방향 및 로고 사용 목적 정리",
            "로고 시안 제작 및 선택 시안 기준 수정",
            "기본 컬러/흑백 버전 정리",
            "AI, PDF, PNG 등 최종 파일 전달",
        ],
    },
    "패키지/상세페이지 디자인": {
        "delivery": "인쇄용 AI/PDF 또는 JPG/PNG 파일",
        "days": 10,
        "market": {
            "summary": "상세페이지 디자인 30~100만원, 디지털 디자인 30~500만원, 펀딩 상세페이지 150만원+",
            "average": 650000,
            "levels": {"기본형": 300000, "표준형": 650000, "고급형": 1500000, "프리미엄": 2500000},
            "source": "쿼이 디자인 견적 가이드, 미더 서비스 단가표",
            "url": SOURCE_LINKS["quai"],
        },
        "items": [
            QuoteItem("기획 및 구성", "제품 콘셉트와 구매 흐름에 맞춘 정보 구조 정리", 1, 0.22),
            QuoteItem("메인 디자인", "브랜드 톤에 맞춘 핵심 디자인 제작", 1, 0.50),
            QuoteItem("문구/소구점 정리", "고객이 이해하기 쉬운 문구와 핵심 소구점 정리", 1, 0.14),
            QuoteItem("최종 파일 정리", "인쇄 또는 업로드가 가능한 최종 파일 정리", 1, 0.14),
        ],
        "included": [
            "제품 콘셉트와 브랜드 방향에 맞춘 디자인 작업",
            "문구, 소구점, 이미지 및 정보 배치 정리",
            "기본 수정 반영",
            "최종 납품용 파일 정리 및 전달",
        ],
    },
    "일러스트/캐릭터": {
        "delivery": "PNG/JPG/PDF 및 원본 파일",
        "days": 14,
        "market": {
            "summary": "공개 평균 자료가 부족해 평균값 확정 전입니다. 작가 경력, 사용 범위, 저작권 조건에 따라 변동이 큽니다.",
            "average": None,
            "levels": {"기본형": 0, "표준형": 0, "고급형": 0, "프리미엄": 0},
            "source": "시장 평균 데이터 보완 필요",
            "url": "",
        },
        "items": [
            QuoteItem("콘셉트 설정", "용도와 분위기에 맞춘 캐릭터/일러스트 방향 정리", 1, 0.18),
            QuoteItem("러프 시안", "구도와 형태를 확인하기 위한 러프 시안 제작", 2, 0.22),
            QuoteItem("본 작업", "선택 시안을 기준으로 완성도 있는 본 작업 진행", 1, 0.48),
            QuoteItem("상업용 파일 정리", "사용 범위에 맞춘 해상도와 파일 형식 정리", 1, 0.12),
        ],
        "included": [
            "작업 용도와 분위기 기준의 콘셉트 정리",
            "러프 시안 및 선택 시안 기준 본 작업",
            "기본 수정 반영",
            "사용 목적에 맞춘 최종 이미지 파일 전달",
        ],
    },
    "영상 편집/모션": {
        "delivery": "MP4 영상 파일",
        "days": 7,
        "market": {
            "summary": "숨고 영상 편집 평균 23만원(10~30만원), 1분 편집 영상 단가표 120만원~",
            "average": 230000,
            "levels": {"기본형": 230000, "표준형": 600000, "고급형": 1200000, "프리미엄": 2500000},
            "source": "숨고 예상 비용 정리, 미더 서비스 단가표",
            "url": SOURCE_LINKS["soomgo"],
        },
        "items": [
            QuoteItem("구성 정리", "원본 자료와 목적에 맞춘 영상 흐름 구성", 1, 0.18),
            QuoteItem("컷 편집", "불필요한 구간을 정리하고 영상 흐름을 편집", 1, 0.36),
            QuoteItem("자막/그래픽", "이해를 돕는 자막, 타이틀, 간단한 그래픽 적용", 1, 0.28),
            QuoteItem("색보정/BGM", "영상 톤 정리, 배경음악 및 효과음 적용", 1, 0.18),
        ],
        "included": [
            "영상 흐름 구성 및 기본 컷 편집",
            "자막, 타이틀, 그래픽 요소 적용",
            "기본 색보정 및 음원/효과음 적용",
            "최종 MP4 파일 전달",
        ],
    },
    "사진 촬영/보정": {
        "delivery": "보정본 JPG 및 원본 협의",
        "days": 7,
        "market": {
            "summary": "제품 촬영 20~80만원, 촬영 패키지 단가표 250만원+",
            "average": 500000,
            "levels": {"기본형": 200000, "표준형": 500000, "고급형": 1200000, "프리미엄": 2500000},
            "source": "쿼이 디자인 견적 가이드, 미더 서비스 단가표",
            "url": SOURCE_LINKS["quai"],
        },
        "items": [
            QuoteItem("촬영 기획", "촬영 목적, 컷 구성, 스타일 방향 정리", 1, 0.18),
            QuoteItem("촬영 진행", "협의된 시간과 컷 수 기준의 촬영 진행", 1, 0.50),
            QuoteItem("셀렉 및 기본 보정", "사용 컷 선별과 톤, 밝기, 색감 보정", 1, 0.18),
            QuoteItem("고급 보정", "피부, 제품, 배경 등 세부 리터칭 작업", 1, 0.14),
        ],
        "included": [
            "촬영 방향 및 컷 구성 정리",
            "협의된 범위 내 촬영 진행",
            "기본 셀렉 및 색감 보정",
            "최종 보정 이미지 파일 전달",
        ],
    },
    "카피/카드뉴스 콘텐츠": {
        "delivery": "문서 파일 또는 업로드용 이미지/텍스트",
        "days": 5,
        "market": {
            "summary": "카드뉴스 정보전달형 40만원, 스토리텔링형 70만원, 스토리디자인형 100~120만원",
            "average": 700000,
            "levels": {"기본형": 400000, "표준형": 700000, "고급형": 1200000, "프리미엄": 2200000},
            "source": "미더 서비스 단가표",
            "url": SOURCE_LINKS["mider"],
        },
        "items": [
            QuoteItem("자료 분석", "브랜드, 상품, 고객층, 목적에 맞춘 자료 정리", 1, 0.18),
            QuoteItem("콘텐츠 구조 기획", "읽는 흐름과 설득 구조에 맞춘 원고 구성", 1, 0.26),
            QuoteItem("본문/카피 작성", "목적에 맞춘 카피, 상세 문구, 콘텐츠 본문 작성", 1, 0.40),
            QuoteItem("수정 및 톤 정리", "피드백 반영과 문체, 톤, 표현 정리", 1, 0.16),
        ],
        "included": [
            "브랜드와 상품 자료 분석",
            "콘텐츠 구조 및 핵심 메시지 정리",
            "목적에 맞춘 본문 작성",
            "기본 수정 및 최종 문구 정리",
        ],
    },
}

QUALITY_LEVELS = {
    "기본형": "시장 하단 참고가",
    "표준형": "시장 평균 또는 중간값",
    "고급형": "전문가/고난도 작업 참고가",
    "프리미엄": "전략/확장/패키지 작업 참고가",
}

MESSAGE_TONES = ["정중한 톤", "친근한 톤", "짧고 깔끔한 톤", "기업용 공식 톤"]
LOGO_POSITIONS = ["상단 왼쪽", "상단 중앙", "상단 오른쪽", "워터마크", "로고 없음"]


def register_fonts() -> tuple[str, str]:
    if os.path.exists(FONT_REGULAR) and os.path.exists(FONT_BOLD):
        pdfmetrics.registerFont(TTFont("Malgun", FONT_REGULAR))
        pdfmetrics.registerFont(TTFont("MalgunBold", FONT_BOLD))
        return "Malgun", "MalgunBold"
    return "Helvetica", "Helvetica-Bold"


FONT_NAME, FONT_BOLD_NAME = register_fonts()


def money(value: int | float | None) -> str:
    if value is None:
        return "자료 보완 필요"
    return f"{int(round(value)):,}원"


def parse_money(value: Any) -> int:
    if isinstance(value, (int, float)):
        return int(value)
    cleaned = "".join(ch for ch in str(value) if ch.isdigit())
    return int(cleaned or 0)


def get_market_total(template_name: str, quality_name: str) -> int:
    return int(CREATIVE_TEMPLATES[template_name]["market"]["levels"].get(quality_name, 0))


def load_items(template_name: str, quality_name: str) -> list[dict[str, Any]]:
    total = get_market_total(template_name, quality_name)
    rows = []
    for item in CREATIVE_TEMPLATES[template_name]["items"]:
        unit_price = int(round((total * item.weight) / item.quantity / 1000) * 1000) if total else 0
        rows.append({"항목": item.name, "설명": item.description, "수량": item.quantity, "단가": unit_price})
    return rows


def seed_state() -> None:
    today = date.today()
    defaults = {
        "template_name": "브랜드/로고 디자인",
        "quality_name": "표준형",
        "quote_number": f"Q-{today.strftime('%Y%m%d')}-001",
        "quote_date": today,
        "valid_until": today + timedelta(days=14),
        "supplier": "블링까미 스튜디오",
        "supplier_email": "",
        "supplier_phone": "",
        "client_name": "고객님",
        "client_email": "",
        "project_name": "브랜드 로고 디자인",
        "delivery_format": CREATIVE_TEMPLATES["브랜드/로고 디자인"]["delivery"],
        "delivery_days": CREATIVE_TEMPLATES["브랜드/로고 디자인"]["days"],
        "deposit_rate": 50,
        "revision_count": 2,
        "logo_position": "상단 오른쪽",
        "message_tone": "정중한 톤",
        "extra_note": "",
        "quote_items": load_items("브랜드/로고 디자인", "표준형"),
        "item_editor_version": 0,
        "generated_pdf": None,
        "generated_pdf_name": "",
        "generated_eml": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_template() -> None:
    template = CREATIVE_TEMPLATES[st.session_state.template_name]
    st.session_state.delivery_format = template["delivery"]
    st.session_state.delivery_days = template["days"]
    st.session_state.quote_items = load_items(st.session_state.template_name, st.session_state.quality_name)
    st.session_state.item_editor_version += 1
    st.session_state.generated_pdf = None
    st.session_state.generated_eml = None


def build_cautions() -> list[str]:
    return [
        f"수정은 {st.session_state.revision_count}회까지 포함됩니다. 추가 수정은 난이도에 따라 별도 비용이 발생할 수 있습니다.",
        f"최종 납품 파일은 {st.session_state.delivery_format} 형식으로 제공됩니다.",
        f"작업 착수 전 계약금 {st.session_state.deposit_rate}% 선입금을 원칙으로 합니다.",
        "상업적 사용 범위, 저작권 양도, 2차 가공 여부는 견적 확정 전 별도 협의가 필요할 수 있습니다.",
        f"본 견적서의 유효기간은 {st.session_state.valid_until.strftime('%Y년 %m월 %d일')}까지입니다.",
    ]


def client_message(items: list[dict[str, Any]]) -> str:
    names = ", ".join(row["항목"] for row in items[:4])
    if st.session_state.message_tone == "친근한 톤":
        opening = f"안녕하세요, {st.session_state.client_name}! 요청주신 창작 작업 견적서를 전달드립니다."
    elif st.session_state.message_tone == "짧고 깔끔한 톤":
        opening = f"안녕하세요, {st.session_state.client_name}. 견적서를 전달드립니다."
    elif st.session_state.message_tone == "기업용 공식 톤":
        opening = f"안녕하세요, {st.session_state.client_name}. 요청하신 {st.session_state.project_name} 견적서를 송부드립니다."
    else:
        opening = f"안녕하세요, {st.session_state.client_name}."

    lines = [
        opening,
        "",
        f"요청주신 '{st.session_state.project_name}' 작업에 대한 견적서를 전달드립니다.",
        f"본 견적에는 {names} 등이 포함되어 있으며, 창작 범위와 납품 형식을 기준으로 산정되었습니다.",
        f"수정은 {st.session_state.revision_count}회까지 포함되며, 최종 파일은 {st.session_state.delivery_format}로 전달드립니다.",
        f"견적 유효기간은 {st.session_state.valid_until.strftime('%Y년 %m월 %d일')}까지입니다.",
    ]
    if st.session_state.extra_note.strip():
        lines.extend(["", st.session_state.extra_note.strip()])
    lines.extend(["", "확인 후 궁금하신 점이 있으시면 편하게 말씀 부탁드립니다.", "감사합니다."])
    return "\n".join(lines)


def make_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("title", fontName=FONT_BOLD_NAME, fontSize=22, leading=28, textColor=colors.HexColor("#172033"), wordWrap="CJK"),
        "sub": ParagraphStyle("sub", fontName=FONT_NAME, fontSize=8.5, leading=13, alignment=TA_RIGHT, textColor=colors.HexColor("#64748B"), wordWrap="CJK"),
        "h2": ParagraphStyle("h2", fontName=FONT_BOLD_NAME, fontSize=11, leading=15, spaceBefore=9, spaceAfter=5, textColor=colors.HexColor("#0F766E"), wordWrap="CJK"),
        "small": ParagraphStyle("small", fontName=FONT_NAME, fontSize=8, leading=12, textColor=colors.HexColor("#334155"), wordWrap="CJK"),
        "bold": ParagraphStyle("bold", parent=base["BodyText"], fontName=FONT_BOLD_NAME, fontSize=8.5, leading=12.5, textColor=colors.HexColor("#172033"), wordWrap="CJK"),
    }


def p(text: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(str(text).replace("\n", "<br/>"), style)


def bullets(items: list[str], style: ParagraphStyle) -> ListFlowable:
    return ListFlowable(
        [ListItem(p(item, style), leftIndent=8, bulletFontName=FONT_NAME) for item in items],
        bulletType="bullet",
        leftIndent=14,
        bulletFontName=FONT_NAME,
        bulletFontSize=7,
    )


def logo_image(uploaded_logo: Any, max_width: float = 34 * mm, max_height: float = 18 * mm) -> Image | None:
    if uploaded_logo is None:
        return None
    image = Image(BytesIO(uploaded_logo.getvalue()))
    ratio = min(max_width / image.imageWidth, max_height / image.imageHeight)
    image.drawWidth = image.imageWidth * ratio
    image.drawHeight = image.imageHeight * ratio
    return image


def build_pdf(items: list[dict[str, Any]], included: list[str], cautions: list[str], message: str, uploaded_logo: Any) -> bytes:
    buffer = BytesIO()
    s = make_styles()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=14 * mm)
    story: list[Any] = []

    left_header = [p("견 적 서", s["title"]), p("CREATIVE QUOTATION", s["small"])]
    right_header = [
        p(f"견적번호: {st.session_state.quote_number}", s["sub"]),
        p(f"견적일: {st.session_state.quote_date.strftime('%Y년 %m월 %d일')}", s["sub"]),
        p(f"유효기간: {st.session_state.valid_until.strftime('%Y년 %m월 %d일')}", s["sub"]),
    ]
    logo = logo_image(uploaded_logo)
    if logo and st.session_state.logo_position == "상단 왼쪽":
        header = Table([[logo, left_header, right_header]], colWidths=[36 * mm, 70 * mm, 60 * mm])
    elif logo and st.session_state.logo_position == "상단 중앙":
        story.extend([logo, Spacer(1, 5 * mm)])
        header = Table([[left_header, right_header]], colWidths=[90 * mm, 76 * mm])
    elif logo and st.session_state.logo_position == "상단 오른쪽":
        header = Table([[left_header, right_header, logo]], colWidths=[76 * mm, 55 * mm, 35 * mm])
    else:
        header = Table([[left_header, right_header]], colWidths=[90 * mm, 76 * mm])
    header.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (-1, 0), (-1, 0), "RIGHT")]))
    story.extend([header, Spacer(1, 8 * mm)])

    info = [
        [p("공급자", s["bold"]), p(st.session_state.supplier, s["small"]), p("고객명", s["bold"]), p(st.session_state.client_name, s["small"])],
        [p("프로젝트명", s["bold"]), p(st.session_state.project_name, s["small"]), p("창작 분야", s["bold"]), p(st.session_state.template_name, s["small"])],
        [p("납품 형식", s["bold"]), p(st.session_state.delivery_format, s["small"]), p("납기 예정", s["bold"]), p(f"착수 후 {st.session_state.delivery_days} 영업일", s["small"])],
    ]
    info_table = Table(info, colWidths=[24 * mm, 62 * mm, 24 * mm, 56 * mm])
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D7DEE8")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(info_table)

    story.append(p("작업 항목", s["h2"]))
    rows = [[p("항목", s["bold"]), p("설명", s["bold"]), p("수량", s["bold"]), p("금액", s["bold"])]]
    for row in items:
        amount = int(row.get("수량", 0)) * parse_money(row.get("단가", 0))
        rows.append([p(row.get("항목", ""), s["small"]), p(row.get("설명", ""), s["small"]), p(row.get("수량", ""), s["small"]), p(money(amount), s["small"])])
    table = Table(rows, colWidths=[37 * mm, 82 * mm, 15 * mm, 32 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#203A43")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D7DEE8")),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(table)

    subtotal = sum(int(row.get("수량", 0)) * parse_money(row.get("단가", 0)) for row in items)
    vat = subtotal * VAT_RATE
    total = subtotal + vat
    totals = Table(
        [[p("총 견적 (부가세 제외)", s["small"]), p(money(subtotal), s["small"])], [p("부가세", s["small"]), p(money(vat), s["small"])], [p("총 견적 (부가세 포함)", s["bold"]), p(money(total), s["bold"])]],
        colWidths=[116 * mm, 50 * mm],
    )
    totals.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "RIGHT"), ("LINEABOVE", (0, 2), (-1, 2), 0.7, colors.HexColor("#0F766E"))]))
    story.extend([Spacer(1, 4 * mm), totals, p("포함 사항", s["h2"]), bullets(included, s["small"]), p("유의사항", s["h2"]), bullets(cautions, s["small"]), p("고객 전달 메모", s["h2"])])

    memo = Table([[p(message, s["small"])]], colWidths=[166 * mm])
    memo.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ("BOX", (0, 0), (-1, -1), 0.35, colors.HexColor("#D7DEE8")),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(memo)

    def footer(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont(FONT_NAME, 7)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(18 * mm, 9 * mm, st.session_state.supplier)
        canvas.drawRightString(192 * mm, 9 * mm, str(doc_obj.page))
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


def build_eml(subject: str, body: str, pdf_bytes: bytes, pdf_name: str) -> bytes:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = st.session_state.supplier_email or "sender@example.com"
    msg["To"] = st.session_state.client_email or "client@example.com"
    msg.set_content(body)
    msg.add_attachment(pdf_bytes, maintype="application", subtype="pdf", filename=pdf_name)
    return msg.as_bytes()


def send_email(host: str, port: int, user: str, password: str, sender: str, recipient: str, subject: str, body: str, pdf_bytes: bytes, pdf_name: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient
    msg.set_content(body)
    msg.add_attachment(pdf_bytes, maintype="application", subtype="pdf", filename=pdf_name)
    with smtplib.SMTP(host, port, timeout=30) as smtp:
        smtp.starttls()
        if user or password:
            smtp.login(user, password)
        smtp.send_message(msg)


def download_button(label: str, data: bytes, filename: str, mime: str) -> None:
    st.download_button(label, data=data, file_name=filename, mime=mime, width="stretch")


st.set_page_config(page_title="창작 프리랜서 견적서 앱", page_icon="📄", layout="wide")
seed_state()

st.markdown(
    """
    <style>
    .block-container { padding-top: 1.2rem; max-width: 1220px; }
    [data-testid="stMetricValue"] { font-size: 1.45rem; }
    .hero-title { font-size: 2.05rem; font-weight: 800; color: #172033; margin-bottom: .2rem; }
    .hero-sub { color: #475569; font-size: 1rem; line-height: 1.6; margin-bottom: .9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)
st.markdown('<div class="hero-title">창작 프리랜서 견적서 자동 생성 앱</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">공개 단가 자료를 기준으로 평균/시장 참고가를 보여주고, 고객이 납득할 수 있는 견적서를 만듭니다.</div>', unsafe_allow_html=True)

top1, top2, top3 = st.columns([1.05, .9, 1.35])
with top1:
    st.selectbox("창작 분야", list(CREATIVE_TEMPLATES.keys()), key="template_name", on_change=reset_template)
with top2:
    st.selectbox("퀄리티 단계", list(QUALITY_LEVELS.keys()), key="quality_name", on_change=reset_template)
with top3:
    market = CREATIVE_TEMPLATES[st.session_state.template_name]["market"]
    target_total = get_market_total(st.session_state.template_name, st.session_state.quality_name)
    st.info(
        f"평균/시장 참고가: {money(market['average'])}\n\n"
        f"선택 단계 기준금액: {money(target_total) if target_total else '자료 보완 필요'}\n\n"
        f"기준: {market['summary']}"
    )
    if market["url"]:
        st.markdown(f"[단가 출처 보기]({market['url']})")
    st.caption(f"출처: {market['source']}")

tab_write, tab_pdf, tab_email = st.tabs(["견적 작성", "PDF 생성", "이메일 전달"])

with tab_write:
    left, right = st.columns(2)
    with left:
        st.subheader("기본 정보")
        a, b = st.columns(2)
        with a:
            st.text_input("견적번호", key="quote_number")
            st.date_input("견적일", key="quote_date")
            st.text_input("공급자", key="supplier")
            st.text_input("공급자 이메일", key="supplier_email")
        with b:
            st.date_input("유효기간", key="valid_until")
            st.text_input("고객명", key="client_name")
            st.text_input("고객 이메일", key="client_email")
            st.text_input("공급자 연락처", key="supplier_phone")
        st.text_input("프로젝트명", key="project_name")
        c, d, e = st.columns(3)
        with c:
            st.text_input("납품 형식", key="delivery_format")
        with d:
            st.number_input("납기 예정(영업일)", min_value=1, max_value=90, step=1, key="delivery_days")
        with e:
            st.number_input("계약금 비율(%)", min_value=0, max_value=100, step=5, key="deposit_rate")
        st.number_input("기본 수정 횟수", min_value=0, max_value=20, step=1, key="revision_count")

    with right:
        st.subheader("브랜드/전달 설정")
        uploaded_logo = st.file_uploader("로고 업로드", type=["png", "jpg", "jpeg"])
        st.selectbox("로고 위치", LOGO_POSITIONS, key="logo_position")
        st.selectbox("전달 메시지 톤", MESSAGE_TONES, key="message_tone")
        st.text_area("고객에게 추가로 전달할 메모", key="extra_note", height=120)

    st.subheader("작업 항목")
    st.caption("단가는 위 시장 참고가를 항목 비중으로 나눠 자동 배분합니다. 실제 작업 범위에 맞게 직접 수정할 수 있습니다.")
    edited = st.data_editor(
        st.session_state.quote_items,
        num_rows="dynamic",
        width="stretch",
        column_config={
            "항목": st.column_config.TextColumn(width="medium"),
            "설명": st.column_config.TextColumn(width="large"),
            "수량": st.column_config.NumberColumn(min_value=1, step=1, width="small"),
            "단가": st.column_config.NumberColumn(min_value=0, step=10000, format="%d원", width="medium"),
        },
        key=f"item_editor_{st.session_state.item_editor_version}",
    )
    st.session_state.quote_items = edited
    subtotal = sum(int(row.get("수량", 0)) * parse_money(row.get("단가", 0)) for row in edited)
    vat = int(round(subtotal * VAT_RATE))
    total = subtotal + vat
    m1, m2, m3 = st.columns(3)
    m1.metric("부가세 제외", money(subtotal))
    m2.metric("부가세", money(vat))
    m3.metric("부가세 포함", money(total))

with tab_pdf:
    current_items = deepcopy(st.session_state.quote_items)
    included = CREATIVE_TEMPLATES[st.session_state.template_name]["included"]
    cautions = build_cautions()
    message = client_message(current_items)

    left, right = st.columns([.95, 1.05])
    with left:
        st.subheader("견적서 요약")
        st.write(f"**창작 분야:** {st.session_state.template_name}")
        st.write(f"**퀄리티:** {st.session_state.quality_name}")
        st.write(f"**납품 형식:** {st.session_state.delivery_format}")
        st.write(f"**납기:** 착수 후 {st.session_state.delivery_days} 영업일")
        st.write("**포함 사항**")
        for item in included:
            st.write(f"- {item}")
        st.write("**유의사항**")
        for item in cautions:
            st.write(f"- {item}")
        if st.button("PDF 생성/새로고침", type="primary", width="stretch"):
            pdf_name = f"{st.session_state.project_name}_견적서.pdf".replace("/", "_").replace("\\", "_")
            st.session_state.generated_pdf = build_pdf(current_items, included, cautions, message, uploaded_logo)
            st.session_state.generated_pdf_name = pdf_name
        if st.session_state.generated_pdf:
            download_button("PDF 다운로드", st.session_state.generated_pdf, st.session_state.generated_pdf_name or "견적서.pdf", "application/pdf")

    with right:
        st.subheader("PDF 미리보기")
        if st.session_state.generated_pdf:
            encoded = base64.b64encode(st.session_state.generated_pdf).decode("utf-8")
            st.markdown(f'<iframe src="data:application/pdf;base64,{encoded}" width="100%" height="720"></iframe>', unsafe_allow_html=True)
        else:
            st.info("왼쪽의 PDF 생성/새로고침 버튼을 누르면 미리보기와 다운로드 버튼이 나타납니다.")

with tab_email:
    current_items = deepcopy(st.session_state.quote_items)
    included = CREATIVE_TEMPLATES[st.session_state.template_name]["included"]
    cautions = build_cautions()
    default_body = client_message(current_items)
    subject = st.text_input("이메일 제목", value=f"[견적서] {st.session_state.project_name}")
    body = st.text_area("이메일 본문", value=default_body, height=260)

    c1, c2 = st.columns(2)
    with c1:
        if st.button("첨부 이메일 파일 생성", type="primary", width="stretch"):
            pdf_name = f"{st.session_state.project_name}_견적서.pdf".replace("/", "_").replace("\\", "_")
            pdf_bytes = build_pdf(current_items, included, cautions, body, uploaded_logo)
            st.session_state.generated_eml = build_eml(subject, body, pdf_bytes, pdf_name)
        if st.session_state.generated_eml:
            download_button("첨부 포함 이메일 파일(.eml) 다운로드", st.session_state.generated_eml, f"{st.session_state.project_name}_견적메일.eml", "message/rfc822")
    with c2:
        mailto = "mailto:" + st.session_state.client_email + "?subject=" + subject.replace(" ", "%20") + "&body=" + body[:1500].replace("\n", "%0D%0A").replace(" ", "%20")
        st.link_button("메일앱에서 본문 열기", mailto, width="stretch")

    with st.expander("SMTP로 바로 이메일 발송하기"):
        smtp_host = st.text_input("SMTP 서버", value="smtp.gmail.com")
        smtp_port = st.number_input("포트", min_value=1, max_value=65535, value=587)
        smtp_user = st.text_input("SMTP 아이디", value=st.session_state.supplier_email)
        smtp_password = st.text_input("SMTP 비밀번호/앱 비밀번호", type="password")
        sender = st.text_input("발신 이메일", value=st.session_state.supplier_email)
        recipient = st.text_input("수신 이메일", value=st.session_state.client_email)
        if st.button("PDF 첨부해서 이메일 보내기", type="primary", width="stretch"):
            if not sender or not recipient or not smtp_host:
                st.warning("발신 이메일, 수신 이메일, SMTP 서버를 입력해주세요.")
            else:
                try:
                    pdf_name = f"{st.session_state.project_name}_견적서.pdf".replace("/", "_").replace("\\", "_")
                    pdf_bytes = build_pdf(current_items, included, cautions, body, uploaded_logo)
                    send_email(smtp_host, int(smtp_port), smtp_user, smtp_password, sender, recipient, subject, body, pdf_bytes, pdf_name)
                    st.success("이메일을 발송했습니다.")
                except Exception as error:
                    st.error("이메일 발송에 실패했습니다. SMTP 정보와 앱 비밀번호를 확인해주세요.")
                    st.code(str(error), language="text")
