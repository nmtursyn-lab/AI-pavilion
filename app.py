import json
import pandas as pd
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(
    page_title="AI-Павильон | Генератор биомических пространств",
    page_icon="🏛️",
    layout="wide",
)

with open("norms_data.json", "r", encoding="utf-8") as f:
    KNOWLEDGE_BASE = json.load(f)

st.title("🏛️ AI-Павильон")
st.subheader("Интеллектуальный генератор и анализатор биомических пространств")
st.caption("Команда «A group» · Группа АЖиОЗ 25-28 · КазГАСА")

with st.sidebar:
    st.header("1. Исходные параметры")
    api_key = st.secrets.get("GEMINI_API_KEY", "") or st.text_input(
        "Gemini API Key (если не задан в Secrets)", type="password"
    )

    pavilion_type = st.selectbox(
        "Назначение павильона",
        [
            "Выставочный павильон современного искусства",
            "Образовательно-лекционный павильон и коворкинг",
            "Эко-павильон в парковой зоне с оранжереей",
            "Мультимедийный шоурум / экспозиционный центр",
        ],
    )

    bionic_form = st.selectbox(
        "Биомический прототип формы",
        list(KNOWLEDGE_BASE["bionic_forms"].keys()),
    )

    col_a, col_b = st.columns(2)
    with col_a:
        total_area = st.number_input("Общая площадь (м²)", min_value=150, max_value=5000, value=850, step=50)
        floors = st.selectbox("Этажность", [1, 2, 3], index=1)
    with col_b:
        visitors = st.number_input("Вместимость (чел.)", min_value=20, max_value=1000, value=180, step=10)
        ceiling_height = st.number_input("Высота этажа (м)", min_value=2.7, max_value=9.0, value=3.9, step=0.3)

    zones = st.multiselect(
        "Обязательные функциональные зоны",
        [
            "Центральный атриум",
            "Выставочный зал",
            "Кафе / лаунж-зона",
            "Открытая эксплуатируемая терраса",
            "Сервисные и санитарные блоки",
            "Центральные эскалаторы и панорамный лифт",
        ],
        default=[
            "Центральный атриум",
            "Выставочный зал",
            "Кафе / лаунж-зона",
            "Открытая эксплуатируемая терраса",
            "Сервисные и санитарные блоки",
            "Центральные эскалаторы и панорамный лифт",
        ],
    )

    site_constraints = st.text_area(
        "Особенности участка и пожелания",
        value="Участок в парковой зоне Алматы, главный фасад ориентирован на юг, нужен акцент на естественное освещение и плавную навигацию посетителей.",
        height=90,
    )

    generate_btn = st.button("🚀 Сгенерировать и проверить концепцию", type="primary", use_container_width=True)

tab1, tab2, tab3 = st.tabs(["📐 Генерация и аудит ИИ", "📊 Предварительный расчёт площадей", "📚 База нормативов и промпт"])

with tab2:
    st.markdown("### Распределение площадей по функциональным блокам")
    weights = {
        "Центральный атриум": 0.18,
        "Выставочный зал": 0.40,
        "Кафе / лаунж-зона": 0.12,
        "Открытая эксплуатируемая терраса": 0.14,
        "Сервисные и санитарные блоки": 0.08,
        "Центральные эскалаторы и панорамный лифт": 0.08,
    }
    selected_weights = {z: weights.get(z, 0.1) for z in zones} if zones else weights
    weight_sum = sum(selected_weights.values())
    rows = []
    for zone_name, w in selected_weights.items():
        share = round((w / weight_sum) * 100, 1)
        area = round(total_area * (w / weight_sum), 1)
        rows.append({"Функциональная зона": zone_name, "Доля (%)": share, "Рекомендуемая площадь (м²)": area})

    df_zones = pd.DataFrame(rows)
    st.dataframe(df_zones, use_container_width=True, hide_index=True)

with tab3:
    st.markdown("### Подключённые данные (`norms_data.json`)")
    st.json(KNOWLEDGE_BASE)

with tab1:
    form_info = KNOWLEDGE_BASE["bionic_forms"][bionic_form]
    norms = KNOWLEDGE_BASE["normative_rules_rk"]

    st.info(
        f"**Выбранная биоформа:** {bionic_form} — {form_info['description']} "
        f"(рекомендуемый пролёт: {form_info['optimal_span_m']})."
    )

    if "ai_result" not in st.session_state:
        st.session_state.ai_result = ""

    if generate_btn:
        if not api_key:
            st.error("Укажите GEMINI_API_KEY в настройках Secrets или в поле слева.")
        else:
            system_prompt = (
                "Ты — ведущий архитектор-аналитик биомических пространств и эксперт по нормативному проектированию "
                "общественных зданий. Твоя задача — на основе параметров участка, выбранной бионической формы и "
                "подключённой базы нормативов выполнить функциональное зонирование павильона, предложить 2 варианта "
                "планировочной организации и провести автоматическую проверку соответствия нормативным критериям."
            )

            user_prompt = f"""
Проанализируй и сформируй архитектурную концепцию павильона по следующим входным данным:
- Назначение: {pavilion_type}
- Биомическая форма: {bionic_form} ({form_info['description']}; конструктив: {form_info['structural_note']})
- Общая площадь: {total_area} м², этажность: {floors}, высота этажа: {ceiling_height} м
- Расчётная вместимость: {visitors} человек
- Обязательные зоны: {', '.join(zones)}
- Условия участка: {site_constraints}

Подключённые нормативные критерии для проверки:
{json.dumps(norms, ensure_ascii=False, indent=2)}

Структурируй ответ строго по 4 разделам:
1. **Архитектурно-бионическая концепция формы и конструктива** (как работает геометрия, свет и потоки).
2. **Функциональное зонирование по этажам** (распределение площадей в м² для атриума, экспозиции, кафе, террасы, вертикальных коммуникаций и сервисных блоков).
3. **Два альтернативных сценария планировки** (Вариант А — центрический вокруг атриума; Вариант Б — линейно-поточный с панорамной террасой) с кратким сравнением.
4. **Проверка соответствия нормативным критериям** (статус ОК / ВНИМАНИЕ / РИСК по высоте помещений, эвакуации, лифтам/эскалаторам, площади кафе и санитарным блокам + рекомендации по доработке).
"""
            with st.spinner("ИИ анализирует участок, строит зонирование и проверяет нормативы..."):
                client = genai.Client(api_key=api_key)
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.5,
                    ),
                )
                st.session_state.ai_result = response.text

    if st.session_state.ai_result:
        st.markdown(st.session_state.ai_result)

        st.divider()
        st.markdown("### 🔄 Итеративное уточнение концепции")
        followup = st.text_input(
            "Задайте уточнение для пересчёта (например: «Увеличь площадь открытой террасы до 20% и оптимизируй потоки для маломобильных групп»):"
        )
        if st.button("Пересчитать с учётом уточнения") and followup:
            if not api_key:
                st.error("Укажите GEMINI_API_KEY.")
            else:
                with st.spinner("ИИ обновляет планировочное решение..."):
                    client = genai.Client(api_key=api_key)
                    refine_prompt = (
                        f"Вот текущая архитектурная концепция павильона:\n{st.session_state.ai_result}\n\n"
                        f"Пользователь внёс уточнение: «{followup}».\n"
                        "Обнови зонирование, пересчитай площади и заново проверь нормативные требования с учётом этой правки."
                    )
                    response = client.models.generate_content(
                        model="gemini-3.8-flash",
                        contents=refine_prompt,
                    )
                    st.session_state.ai_result = response.text
                    st.rerun()
    else:
        st.markdown(
            "👈 Задайте параметры участка и павильона на панели слева и нажмите **«Сгенерировать и проверить концепцию»**."
        )
