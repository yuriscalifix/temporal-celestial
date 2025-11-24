from app.graphs.messages.state import GState

async def advise_node(state: GState) -> GState:
    msg = "Потрібна додаткова перевірка перед підбором деталі."
    if state.get("lookups", 0) >= 2:
        msg = "Потрібна допомога менеджера для підбору."
    elif not state.get("pinecone_results"):
        msg = "Цієї позиції немає в каталозі зараз або потрібна ручна перевірка."
        
    escalation_msg = "Можу з'єднати з менеджером зараз - напишіть ім'я та номер у форматі +380XXXXXXXXX. Вайбер +38(068)950-10-10, телефон +38(050)950-10-10, email office@knr.net.ua, Пн-Пт 09:00-19:00."
    
    state["current_stage"] = "CONFIRM"
    state["reply"] = f"{msg}\n{escalation_msg}"
    state["output_event"] = "escalation"
    return state
