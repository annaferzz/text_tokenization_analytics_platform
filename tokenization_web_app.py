"""
Веб-интерфейс для анализа токенизации
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from collections import Counter
import json
import numpy as np
from typing import List, Dict
from datetime import datetime
from text_cleaner import clean_text
from universal_preprocessor import normalize_text
from nltk.tokenize import word_tokenize, RegexpTokenizer
from nltk.stem.snowball import SnowballStemmer
import string

try:
    import razdel
except ImportError:
    razdel = None

try:
    import pymorphy3
    morph = pymorphy3.MorphAnalyzer()
except ImportError:
    morph = None

try:
    from wordcloud import WordCloud
    import matplotlib.pyplot as plt
except ImportError:
    WordCloud = None

st.set_page_config(
    page_title="Инструмент анализа текста",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

if 'analysis_complete' not in st.session_state:
    st.session_state.analysis_complete = False
if 'stats' not in st.session_state:
    st.session_state.stats = None
if 'tokens' not in st.session_state:
    st.session_state.tokens = None
if 'normalized_tokens' not in st.session_state:
    st.session_state.normalized_tokens = None
if 'method_info' not in st.session_state:
    st.session_state.method_info = {}

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    * {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background: linear-gradient(135deg, #e0c3fc 0%, #8ec5fc 100%);
    }

    .main .block-container {
        padding: 2rem 3rem;
        max-width: 1400px;
    }

    h1 {
        color: #1e1e2f;
        font-weight: 700;
        font-size: 2.5rem;
        margin-bottom: 0.5rem;
    }

    h2 {
        color: #2d3748;
        font-weight: 600;
        font-size: 1.25rem;
        margin-top: 2rem;
        margin-bottom: 1rem;
    }

    h3 {
        color: #4a5568;
        font-weight: 600;
        font-size: 1rem;
    }

    [data-testid="stMetric"] {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 8px 32px rgba(102, 126, 234, 0.2);
        border: none;
        transition: all 0.3s ease;
    }

    [data-testid="stMetric"]:hover {
        transform: translateY(-4px);
        box-shadow: 0 12px 40px rgba(102, 126, 234, 0.3);
    }

    [data-testid="stMetricValue"] {
        font-size: 2.5rem;
        color: white;
        font-weight: 800;
        text-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        margin-bottom: 0.5rem;
    }

    [data-testid="stMetricLabel"] {
        font-size: 0.9rem;
        color: rgba(255, 255, 255, 0.9);
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        margin-top: 0.5rem;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
        border-right: 1px solid #e2e8f0;
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p {
        color: #1e293b !important;
    }

    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 0.95rem;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
    }

    .stDownloadButton > button {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 0.95rem;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(245, 87, 108, 0.3);
    }

    .stDownloadButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(245, 87, 108, 0.4);
    }

    .stTextArea textarea {
        border-radius: 12px;
        border: 2px solid #e2e8f0;
        font-family: 'Monaco', 'Menlo', monospace;
        background: white;
        transition: border-color 0.3s ease;
    }

    .stTextArea textarea:focus {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
    }

    .stSelectbox > div > div {
        border-radius: 12px;
        border: 2px solid #e2e8f0;
        background: white;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
        transition: all 0.3s ease;
    }

    .stSelectbox > div > div:hover {
        border-color: #667eea;
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.15);
    }

    .stSelectbox > div > div:focus-within {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
    }

    .stSelectbox [data-baseweb="select"] {
        background: transparent;
        border: none;
        font-weight: 500;
        color: #2d3748;
    }

    .stSelectbox [data-baseweb="select"]:hover {
        background: transparent;
    }

    .stRadio > div {
        border-radius: 12px;
        background: white;
        padding: 0.5rem;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
    }

    .stCheckbox {
        padding: 0.25rem 0;
    }

    .stAlert {
        border-radius: 12px;
        border: none;
        background: rgba(255, 255, 255, 0.9);
        backdrop-filter: blur(10px);
    }

    [data-testid="stDataFrame"] {
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.07);
    }

    hr {
        margin: 2rem 0;
        border: none;
        height: 1px;
        background: linear-gradient(to right, transparent, #e2e8f0, transparent);
    }

    .js-plotly-plot {
        border-radius: 16px;
        background: white;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
        padding: 1rem;
        overflow: hidden;
        max-width: 100%;
    }

    .js-plotly-plot .plotly {
        max-width: 100% !important;
        height: auto !important;
    }

    .js-plotly-plot .plotly .main-svg {
        max-width: 100% !important;
        height: auto !important;
    }

    /* Автоматическое растягивание элементов */
    .stPlotlyChart {
        width: 100% !important;
    }

    .stDataFrame {
        width: 100% !important;
    }

    .stPyplot {
        width: 100% !important;
    }
</style>
""", unsafe_allow_html=True)


def tokenize_text(text: str, method: str) -> List[str]:
    if method == "Наивная (по пробелам)":
        return text.split()
    elif method == "Регулярные выражения":
        tokenizer = RegexpTokenizer(r'\w+')
        return tokenizer.tokenize(text)
    elif method == "NLTK":
        try:
            return word_tokenize(text, language='russian')
        except:
            return text.split()
    elif method == "Razdel" and razdel:
        return [token.text for token in razdel.tokenize(text)]
    return text.split()

def normalize_tokens(tokens: List[str], method: str) -> List[str]:
    if method == "Без нормализации":
        return tokens
    elif method == "Стемминг (Snowball)":
        stemmer = SnowballStemmer("russian")
        return [stemmer.stem(token) for token in tokens]
    elif method == "Лемматизация (pymorphy3)" and morph:
        return [morph.parse(token)[0].normal_form for token in tokens]
    return tokens

def calculate_statistics(tokens: List[str]) -> Dict:
    if not tokens:
        return {
            'total_tokens': 0,
            'unique_tokens': 0,
            'avg_token_length': 0,
            'most_common': [],
            'token_counts': Counter(),
            'token_lengths': []
        }

    token_counts = Counter(tokens)
    return {
        'total_tokens': len(tokens),
        'unique_tokens': len(set(tokens)),
        'avg_token_length': sum(len(t) for t in tokens) / len(tokens),
        'most_common': token_counts.most_common(100),
        'token_counts': token_counts,
        'token_lengths': [len(t) for t in tokens]
    }

def calculate_oov(token_counts: Counter, threshold: int = 2) -> float:
    if not token_counts:
        return 0
    rare_count = sum(1 for count in token_counts.values() if count < threshold)
    return (rare_count / len(token_counts)) * 100


def plot_token_length_distribution(token_lengths: List[int]):
    if not token_lengths:
        return None

    df = pd.DataFrame({'Длина': token_lengths})
    fig = px.histogram(
        df,
        x='Длина',
        nbins=30,
        title='Распределение длин токенов',
        labels={'Длина': 'Длина токена', 'count': 'Количество'},
        color_discrete_sequence=['#667eea']
    )
    fig.update_layout(
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(size=12, family='Inter, sans-serif', color='#2d3748'),
        title_font_size=16,
        title_font_weight=600,
        height=400,  # Уменьшенная высота
        showlegend=False,
        margin=dict(l=20, r=20, t=50, b=20),
        autosize=True
    )
    fig.update_xaxes(showgrid=True, gridcolor='#f7fafc')
    fig.update_yaxes(showgrid=True, gridcolor='#f7fafc')
    return fig

def plot_top_tokens(most_common: List[tuple], top_n: int = 20):
    if not most_common:
        return None

    tokens, counts = zip(*most_common[:top_n])
    df = pd.DataFrame({'Токен': tokens, 'Частота': counts})

    fig = px.bar(
        df,
        x='Частота',
        y='Токен',
        orientation='h',
        title=f'Топ-{top_n} наиболее частотных токенов',
        color='Частота',
        color_continuous_scale=[[0, '#e0c3fc'], [0.5, '#a18cd1'], [1, '#764ba2']]
    )
    fig.update_layout(
        yaxis={'categoryorder': 'total ascending'},
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(size=11, family='Inter, sans-serif', color='#2d3748'),
        title_font_size=16,
        title_font_weight=600,
        height=400,  # Уменьшенная высота
        margin=dict(l=20, r=20, t=50, b=20),
        coloraxis_showscale=False,
        autosize=True
    )
    fig.update_xaxes(showgrid=True, gridcolor='#f7fafc')
    fig.update_yaxes(showgrid=False)
    return fig

def plot_zipf_law(token_counts: Counter):
    if not token_counts:
        return None, 0

    frequencies = sorted(token_counts.values(), reverse=True)
    ranks = list(range(1, len(frequencies) + 1))

    C = frequencies[0]
    theoretical_zipf = [C / r for r in ranks]

    log_ranks = np.log10(ranks)
    log_frequencies = np.log10(frequencies)
    log_theoretical = np.log10(theoretical_zipf)

    coeffs = np.polyfit(log_ranks, log_frequencies, 1)
    alpha = -coeffs[0]
    regression_line = coeffs[0] * log_ranks + coeffs[1]

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=log_ranks,
        y=log_frequencies,
        mode='markers',
        marker=dict(size=5, color='#667eea', opacity=0.6),
        name='Фактические данные'
    ))

    fig.add_trace(go.Scatter(
        x=log_ranks,
        y=log_theoretical,
        mode='lines',
        line=dict(color='#f5576c', dash='dash', width=2),
        name='Теор. кривая Ципфа'
    ))

    fig.add_trace(go.Scatter(
        x=log_ranks,
        y=regression_line,
        mode='lines',
        line=dict(color='#4fd1c5', width=2),
        name=f'Регрессия (α={alpha:.3f})'
    ))

    fig.update_layout(
        title='Закон Ципфа',
        xaxis_title='log₁₀(Ранг)',
        yaxis_title='log₁₀(Частота)',
        plot_bgcolor='white',
        paper_bgcolor='white',
        font=dict(size=12, family='Inter, sans-serif', color='#2d3748'),
        title_font_size=16,
        title_font_weight=600,
        height=400,
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        margin=dict(l=20, r=20, t=70, b=20),
        autosize=True
    )
    fig.update_xaxes(showgrid=True, gridcolor='#f7fafc')
    fig.update_yaxes(showgrid=True, gridcolor='#f7fafc')

    return fig, alpha

def create_wordcloud(token_counts: Counter):
    if not WordCloud or not token_counts:
        return None

    top_tokens = dict(token_counts.most_common(100))

    wordcloud = WordCloud(
        width=800,
        height=400,
        background_color='white',
        colormap='twilight',
        relative_scaling=0.5,
        min_font_size=10
    ).generate_from_frequencies(top_tokens)

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.imshow(wordcloud, interpolation='bilinear')
    ax.axis('off')
    ax.set_title('Облако слов:',
                 fontsize=14, fontweight=600, pad=15, family='sans-serif')
    plt.tight_layout(pad=0)

    return fig

# ===== ФУНКЦИИ ЭКСПОРТА =====

def generate_html_report(stats: Dict, method_info: Dict) -> str:
    html_template = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>Отчет по анализу токенизации</title>
        <style>
            body {{
                font-family: 'Inter', sans-serif;
                max-width: 1200px;
                margin: 0 auto;
                padding: 2rem;
                background: linear-gradient(135deg, #e0c3fc 0%, #8ec5fc 100%);
            }}
            .container {{
                background: white;
                border-radius: 16px;
                padding: 2rem;
                box-shadow: 0 4px 20px rgba(0,0,0,0.1);
            }}
            h1 {{
                color: #1e1e2f;
                border-bottom: 3px solid #667eea;
                padding-bottom: 1rem;
            }}
            .metrics {{
                display: grid;
                grid-template-columns: repeat(4, 1fr);
                gap: 1rem;
                margin: 2rem 0;
            }}
            .metric {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 1.5rem;
                border-radius: 12px;
                text-align: center;
            }}
            .metric-label {{
                font-size: 0.875rem;
                opacity: 0.9;
                text-transform: uppercase;
                letter-spacing: 0.05em;
            }}
            .metric-value {{
                font-size: 2rem;
                font-weight: 700;
                margin-top: 0.5rem;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-top: 2rem;
            }}
            th, td {{
                padding: 0.75rem;
                text-align: left;
                border-bottom: 1px solid #e2e8f0;
            }}
            th {{
                background: #f7fafc;
                font-weight: 600;
                color: #2d3748;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>📊 Отчет по анализу токенизации</h1>

            <p><strong>Дата:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            <p><strong>Токенизация:</strong> {method_info.get('tokenization', 'N/A')}</p>
            <p><strong>Нормализация:</strong> {method_info.get('normalization', 'N/A')}</p>

            <div class="metrics">
                <div class="metric">
                    <div class="metric-label">Всего токенов</div>
                    <div class="metric-value">{stats['total_tokens']:,}</div>
                </div>
                <div class="metric">
                    <div class="metric-label">Уникальных</div>
                    <div class="metric-value">{stats['unique_tokens']:,}</div>
                </div>
                <div class="metric">
                    <div class="metric-label">Средняя длина</div>
                    <div class="metric-value">{stats['avg_token_length']:.1f}</div>
                </div>
                <div class="metric">
                    <div class="metric-label">Доля OOV</div>
                    <div class="metric-value">{calculate_oov(stats['token_counts']):.1f}%</div>
                </div>
            </div>

            <h2>Топ-50 токенов</h2>
            <table>
                <thead>
                    <tr>
                        <th>Ранг</th>
                        <th>Токен</th>
                        <th>Частота</th>
                        <th>Доля (%)</th>
                    </tr>
                </thead>
                <tbody>
    """

    for i, (token, count) in enumerate(stats['most_common'][:50], 1):
        percentage = (count / stats['total_tokens']) * 100
        html_template += f"""
                    <tr>
                        <td>{i}</td>
                        <td>{token}</td>
                        <td>{count}</td>
                        <td>{percentage:.2f}%</td>
                    </tr>
        """

    html_template += """
                </tbody>
            </table>
        </div>
    </body>
    </html>
    """

    return html_template


st.markdown("# 📊 Инструмент анализа текста")
st.markdown("##### Продвинутый анализ токенизации и нормализации текста")

# Боковая панель
with st.sidebar:
    st.markdown("## ⚙️ Настройки")

    data_source = st.radio(
        "Источник данных",
        ["Ввести текст", "Загрузить файл"],
        help="Выберите способ ввода"
    )

    st.markdown("---")

    language = st.selectbox("🌍 Язык", ["Русский", "Английский"], index=0)

    tokenization_method = st.selectbox(
        "🔤 Токенизация",
        ["NLTK", "Razdel", "Регулярные выражения", "Наивная (по пробелам)"],
        index=0
    )

    normalization_method = st.selectbox(
        "✨ Нормализация",
        ["Без нормализации", "Стемминг (Snowball)", "Лемматизация (pymorphy3)"],
        index=0
    )

    st.markdown("---")
    st.markdown("### 📊 Визуализация")
    show_length_dist = st.checkbox("Распределение длин", value=True)
    show_freq_chart = st.checkbox("Частотность", value=True)
    show_zipf = st.checkbox("Закон Ципфа", value=True)
    show_wordcloud = st.checkbox("Облако слов", value=True)
    top_n = st.slider("Топ-N токенов", 10, 50, 20)

col1, col2 = st.columns([2, 1])

with col1:
    if data_source == "Ввести текст":
        input_text = st.text_area(
            "Введите текст для анализа",
            height=200,
            placeholder="Вставьте текст...",
            help="Введите текст для обработки"
        )
    else:
        uploaded_file = st.file_uploader(
            "Загрузите файл",
            type=["txt", "jsonl"],
            help="TXT или JSONL"
        )
        input_text = ""
        if uploaded_file:
            try:
                content = uploaded_file.getvalue().decode('utf-8')

                if uploaded_file.name.endswith('.jsonl'):
                    texts = []
                    lines_processed = 0
                    errors = 0

                    lines = content.splitlines()

                    for idx, line in enumerate(lines):
                        line = line.strip()
                        if not line:
                            continue

                        try:
                            article = json.loads(line)

                            text_content = None
                            if 'text_cleaned' in article and article['text_cleaned']:
                                text_content = article['text_cleaned']
                            elif 'text' in article and article['text']:
                                text_content = article['text']

                            if text_content:
                                cleaned_article = clean_text(
                                    text_content,
                                    remove_boilerplate_block=True,
                                    remove_html_tags=True,
                                    remove_special=True,
                                    normalize_spaces=True,
                                    lowercase=True,
                                    filter_stopwords=True
                                )

                                texts.append(cleaned_article)
                                lines_processed += 1

                        except json.JSONDecodeError as e:
                            errors += 1
                            if errors == 1:
                                st.warning(f"⚠️ Ошибка парсинга строки {idx}: {str(e)[:100]}")
                            continue

                    input_text = ' '.join(texts)

                    st.success(f"""
                        ✅ **Обработано:**
                        - Строк в файле: {len(lines)}
                        - Успешно загружено статей: {lines_processed}
                        - Ошибок парсинга: {errors}
                        - Всего символов: {len(input_text):,}
                        - Ожидаемое количество токенов: ~{len(input_text.split()):,}
                        """)

                else:
                    input_text = content
                    st.success(f"✅ Загружено: {len(input_text):,} символов")

            except Exception as e:
                st.error(f"❌ Ошибка загрузки: {e}")
                import traceback

                st.code(traceback.format_exc())

with col2:
    st.markdown("<br>", unsafe_allow_html=True)
    st.info(f"""
    **Параметры:**
    - Язык: {language}
    - Токенизация: {tokenization_method}
    - Нормализация: {normalization_method}
    """)

if st.button("🚀 Запустить анализ", width="stretch"):
    if not input_text:
        st.warning("⚠️ Введите текст")
    else:
        with st.spinner('Обработка...'):
            st.info(f"""
            📊 **Перед обработкой:**
            - Символов в input_text: {len(input_text):,}
            - Слов (примерно): {len(input_text.split()):,}
            """)
            cleaned_text = clean_text(
                input_text,
                remove_boilerplate_block=False,
                remove_html_tags=True,
                remove_special=True,
                normalize_spaces=True,
                lowercase=True,
                filter_stopwords=True
            )
            st.info(f"✅ После очистки: {len(cleaned_text):,} символов")
            # Нормализация
            normalized_text = normalize_text(
                cleaned_text,
                replace_url=True,
                replace_email=True,
                replace_num=True,
                expand_abbr=True,
                std_punctuation=True,
                std_whitespace=True,
                url_token='<URL>',
                email_token='<EMAIL>',
                num_token='<NUM>'
            )
            st.info(f"✅ После нормализации: {len(normalized_text):,} символов")

            # Токенизация
            tokens = tokenize_text(normalized_text, tokenization_method)
            nltk_artifacts = {'``', "''", '...', '--', '—'}

            tokens = [
                t for t in tokens
                if t not in string.punctuation
                   and t not in nltk_artifacts
                   and len(t) > 1
            ]
            normalized_tokens = normalize_tokens(tokens, normalization_method)
            stats = calculate_statistics(normalized_tokens)
            st.info(f"✅ После токенизации: {len(tokens):,} токенов")

            st.session_state.analysis_complete = True
            st.session_state.stats = stats
            st.session_state.tokens = tokens
            st.session_state.normalized_tokens = normalized_tokens
            st.session_state.method_info = {
                'tokenization': tokenization_method,
                'normalization': normalization_method
            }

if st.session_state.analysis_complete and st.session_state.stats:
    stats = st.session_state.stats
    oov_rate = calculate_oov(stats['token_counts'])

    st.markdown("---")
    st.markdown("## 📈 Результаты")

    cols = st.columns(4)
    cols[0].metric("Всего токенов", f"{stats['total_tokens']:,}")
    cols[1].metric("Уникальных", f"{stats['unique_tokens']:,}")
    cols[2].metric("Средняя длина", f"{stats['avg_token_length']:.1f}")
    cols[3].metric("Доля OOV", f"{oov_rate:.1f}%")

    st.markdown("---")
    st.markdown("## 📊 Графики")

    viz_col1, viz_col2 = st.columns(2)

    with viz_col1:
        if show_length_dist:
            fig = plot_token_length_distribution(stats['token_lengths'])
            if fig:
                st.plotly_chart(fig, config={'displayModeBar': False, 'responsive': True})

        if show_zipf:
            fig, alpha = plot_zipf_law(stats['token_counts'])
            if fig:
                st.plotly_chart(fig, config={'displayModeBar': False, 'responsive': True})

                deviation = abs(1.0 - alpha)
                if deviation < 0.1:
                    st.success(f"✅ Закон Ципфа выполняется (α={alpha:.3f})")
                elif deviation < 0.3:
                    st.warning(f"⚠️ Частично (α={alpha:.3f})")
                else:
                    st.error(f"❌ Не выполняется (α={alpha:.3f})")

    with viz_col2:
        if show_freq_chart:
            fig = plot_top_tokens(stats['most_common'], top_n)
            if fig:
                st.plotly_chart(fig, config={'displayModeBar': False, 'responsive': True})

        if show_wordcloud and WordCloud:
            fig = create_wordcloud(stats['token_counts'])
            if fig:
                st.pyplot(fig)

    st.markdown("---")
    st.markdown("### 📋 Статистика")

    df = pd.DataFrame(stats['most_common'][:50], columns=['Токен', 'Частота'])
    df['Доля (%)'] = (df['Частота'] / stats['total_tokens'] * 100).round(2)
    df.insert(0, 'Ранг', range(1, len(df) + 1))
    st.dataframe(df, height=400)

    st.markdown("---")
    st.markdown("## 💾 Экспорт отчета")

    export_col1, export_col2, export_col3 = st.columns(3)

    with export_col1:
        csv = df.to_csv(index=False)
        st.download_button(
            "⬇️ CSV",
            csv,
            f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "text/csv",
            width='stretch'
        )

    with export_col2:
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'settings': st.session_state.method_info,
            'metrics': {
                'total_tokens': stats['total_tokens'],
                'unique_tokens': stats['unique_tokens'],
                'avg_length': stats['avg_token_length'],
                'oov_rate': oov_rate
            },
            'top_tokens': stats['most_common'][:50]
        }
        json_data = json.dumps(report_data, ensure_ascii=False, indent=2)
        st.download_button(
            "⬇️ JSON",
            json_data,
            f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            "application/json",
            width='stretch'
        )

    with export_col3:
        html_report = generate_html_report(stats, st.session_state.method_info)
        st.download_button(
            "⬇️ HTML",
            html_report,
            f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html",
            "text/html",
            width='stretch'
        )


st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #64748b; padding: 1rem;'>
    <p style='margin: 0;'>Учебная работа по предмету NLP | Шумихина Анна 09-415(1)</p>
</div>
""", unsafe_allow_html=True)
