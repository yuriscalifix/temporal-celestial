from app.graphs.messages.state import GState

async def greeting_node(state: GState) -> GState:
    state["greeted"] = True
    state["current_stage"] = "INTAKE"
    state["reply"] = "Доброго дня! 👋\nМакс з KNR-Auto на зв'язку.\nУ нас великий склад оригінальних запчастин та аналогів для JAC, FAW, Foton, DF, Great Wall, Haval, BYD. Якщо щось не працює або просто потрібна деталь - скажіть. Підберемо швидко.\nЯка у вас марка авто? 🚗"
    state["output_event"] = "simple_answer"
    return state
