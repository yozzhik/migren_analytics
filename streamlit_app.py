import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

# Настройка страницы
st.set_page_config(
    page_title="Нейро-Мониторинг Мигрени",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Стилизация интерфейса
st.markdown("""
    <style>
    .main-title { font-size:32px; font-weight:bold; color:#1E3A8A; margin-bottom:10px; }
    .subtitle { font-size:16px; color:#4B5563; margin-bottom:30px; }
    .metric-card { background-color:#F3F4F6; padding:15px; border-radius:10px; box-shadow: 1px 1px 5px rgba(0,0,0,0.05); }
    .warning-box { background-color:#FEE2E2; border-left: 5px solid #EF4444; padding:15px; border-radius:5px; color:#991B1B; }
    </style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🧠 Аналитическая панель: Центральная Сенситизация и Мигрень</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Доказательный инструмент для оценки хронизации, рисков лекарственного абузуса (MOH) и вегетативного ответа.</div>', unsafe_allow_html=True)

# Боковая панель для загрузки
st.sidebar.header("📥 Загрузка данных")
uploaded_file = st.sidebar.file_uploader("Загрузите CSV или Excel файл дневника мигрени", type=["csv", "xlsx"])

def classify_meds(med_string):
    if pd.isna(med_string) or str(med_string).strip().lower() in ['нет', '']:
        return 'Без лекарств'
    med_lower = str(med_string).lower()
    is_triptan = 'сумотриптан' in med_lower or 'триптан' in med_lower
    is_nsaid = any(x in med_lower for x in ['ибупрофен', 'кеторол', 'немисулид', 'анальгин', 'димедрол', 'нурофен', 'парацетамол'])
    
    if is_triptan and is_nsaid:
        return 'Триптаны + НПВП'
    elif is_triptan:
        return 'Триптаны'
    elif is_nsaid:
        return 'НПВП / Анальгетики'
    return 'Другие препараты'

if uploaded_file is not None:
    try:
        # Определение формата и чтение
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
            
        # Проверка наличия нужной вкладки или структуры
        if 'Дата' not in df.columns and len(df.columns) == 1:
            st.warning("Похоже, это многостраничный Excel. Пытаюсь прочитать нужный лист...")
            df = pd.read_excel(uploaded_file, sheet_name="Записи опросов")

        # Базовая предобработка данных
        df['Дата'] = pd.to_datetime(df['Дата'], errors='coerce').dt.date
        df = df.dropna(subset=['Дата']).sort_values('Дата')
        df['Интенсивность боли'] = pd.to_numeric(df['Интенсивность боли'], errors='coerce').fillna(0)
        
        # Классификация медикаментов
        df['Категория лекарств'] = df['Принятые медикаменты'].apply(classify_meds)
        
        # Расчет метрик
        total_days = len(df)
        pain_days = len(df[df['Головная боль'] == 'Да'])
        med_days = len(df[df['Категория лекарств'] != 'Без лекарств'])
        triptan_days = len(df[df['Категория лекарств'].isin(['Триптаны', 'Триптаны + НПВП'])])
        avg_intensity = df[df['Интенсивность боли'] > 0]['Интенсивность боли'].mean()
        
        # --- БЛОК 1: МЕТРИКИ ---
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.markdown(f"<div class='metric-card'><b>Дней в дневнике</b><br><span style='font-size:24px; color:#1F2937;'>{total_days}</span></div>", unsafe_allow_html=True)
        with col2:
            st.markdown(f"<div class='metric-card'><b>Дней с болью</b><br><span style='font-size:24px; color:#DC2626;'>{pain_days} ({int(pain_days/total_days*100)}%)</span></div>", unsafe_allow_html=True)
        with col3:
            st.markdown(f"<div class='metric-card'><b>Дней с приемом лекарств</b><br><span style='font-size:24px; color:#D97706;'>{med_days}</span></div>", unsafe_allow_html=True)
        with col4:
            st.markdown(f"<div class='metric-card'><b>Ср. интенсивность боли</b><br><span style='font-size:24px; color:#7C3AED;'>{avg_intensity:.1f} / 10</span></div>", unsafe_allow_html=True)
            
        st.write("")
        
        # Предупреждение о риске MOH (абузуса)
        if triptan_days >= 8 or med_days >= 10:
            st.markdown(f"""
            <div class="warning-box">
                <b>⚠️ ВНИМАНИЕ: Критический риск лекарственного абузуса (MOH)!</b><br>
                Вы приняли специфические препараты (триптаны) {triptan_days} раз за отчетный период. 
                Прием триптанов ≥10 дней в месяц или НПВП ≥15 дней в месяц перестраивает работу синапсов головного мозга, 
                вызывая рикошетные (rebound) боли. Мозг теряет способность самостоятельно подавлять болевые сигналы.
            </div>
            """, unsafe_allow_html=True)
            
        st.write("---")
        
        # --- БЛОК 2: ГРАФИКИ ---
        g1, g2 = st.columns([2, 1])
        
        with g1:
            st.subheader("📊 Хроника приступов и фармакологическая нагрузка")
            
            fig = go.Figure()
            # Линия интенсивности боли
            fig.add_trace(go.Scatter(
                x=df['Дата'], y=df['Интенсивность боли'],
                mode='lines+markers', name='Интенсивность (0-10)',
                line=dict(color='#EF4444', width=3),
                marker=dict(size=8)
            ))
            # Столбцы принятых медикаментов
            fig.add_trace(go.Bar(
                x=df['Дата'], y=df['Интенсивность боли'],
                name='Факт приема лекарств',
                marker_color=df['Категория лекарств'].map({
                    'Без лекарств': 'rgba(156, 163, 175, 0.2)',
                    'Триптаны': 'rgba(31, 41, 55, 0.7)',
                    'НПВП / Анальгетики': 'rgba(245, 158, 11, 0.7)',
                    'Триптаны + НПВП': 'rgba(220, 38, 38, 0.8)'
                }),
                hovertext=df['Принятые медикаменты']
            ))
            
            fig.update_layout(
                hovermode="x unified",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                margin=dict(l=20, r=20, t=30, b=20),
                yaxis=dict(title="Баллы боли / Факторы", range=[0, 11])
            )
            st.plotly_chart(fig, use_container_width=True)

        with g2:
            st.subheader("🍕 Структура медикаментов")
            med_counts = df['Категория лекарств'].value_counts()
            fig_pie = px.pie(
                names=med_counts.index, 
                values=med_counts.values,
                color=med_counts.index,
                color_discrete_map={
                    'Без лекарств': '#E5E7EB',
                    'Триптаны': '#1F2937',
                    'НПВП / Анальгетики': '#F59E0B',
                    'Триптаны + НПВП': '#DC2626'
                }
            )
            fig_pie.update_layout(margin=dict(l=20, r=20, t=30, b=20))
            st.plotly_chart(fig_pie, use_container_width=True)
            
        # --- БЛОК 3: ТРИГГЕРЫ И ВЕГЕТАТИКА ---
        st.write("---")
        st.subheader("🔍 Анализ сопутствующих факторов и паттернов")
        
        c1, c2, c3 = st.columns(3)
        
        with c1:
            st.markdown("**💥 Доминирующие триггеры:**")
            all_triggers = df['Триггеры'].dropna().str.split(', ').explode()
            if not all_triggers.empty:
                trigger_counts = all_triggers.value_counts()
                for trig, count in trigger_counts.items():
                    st.write(f"• {trig}: `{count} раз(а)`")
            else:
                st.write("_Триггеры не указаны_")
                
        with c2:
            st.markdown("**🤢 Вегетативное сопровождение:**")
            nausea = df['Тошнота'].value_counts().get('Да', 0)
            photo = df['ФоТофобия'].value_counts().get('Да', 0)
            phono = df['ФоНофобия'].value_counts().get('Да', 0)
            st.write(f"• Тошнота: `{nausea} приступов`")
            st.write(f"• Фотофобия (свет): `{photo} приступов`")
            st.write(f"• Фонофобия (звук): `{phono} приступов`")
            st.write(f"_Высокие показатели подтверждают сенситизацию ствола мозга._")

        with c3:
            st.markdown("**📍 Локализация и характер:**")
            loc = df['Локализация'].value_counts().idxmax() if df['Локализация'].notna().any() else "Не указано"
            char = df['Характер'].value_counts().idxmax() if df['Характер'].notna().any() else "Не указано"
            st.write(f"• Преобладающее место: `{loc}`")
            st.write(f"• Основной характер боли: `{char}`")

    except Exception as e:
        st.error(f"Ошибка при обработке файла: {e}. Убедитесь, что структура файла соответствует стандартному выгруженному дневнику бота.")
else:
    st.info("💡 Ожидание загрузки файла. Перетащите ваш файл `.csv` или `.xlsx` в панель слева, чтобы развернуть интерактивный анализ.")
