from agents import HostedMCPTool, WebSearchTool, RunContextWrapper, Agent, ModelSettings, TResponseInputItem, Runner, RunConfig, trace
from pydantic import BaseModel
from openai.types.shared.reasoning import Reasoning

# Tool definitions
mcp = HostedMCPTool(tool_config={
  "type": "mcp",
  "server_label": "Pica_Google_calendar",
  "server_url": "https://mcp.picaos.com/mcp",
  "authorization": "{\"expression\":\"\\"sk_test_atNy_c2ljMj7jvsdM1yWYJZioSTdYzX51S2Uw0g_Fzo\\"\",\"format\":\"cel\"}",
  "allowed_tools": [
    "list_pica_integrations",
    "search_pica_platform_actions",
    "get_pica_action_knowledge",
    "execute_pica_action"
  ],
  "require_approval": "always"
})
mcp1 = HostedMCPTool(tool_config={
  "type": "mcp",
  "server_label": "PicaSearch",
  "server_url": "https://mcp.picaos.com/mcp",
  "authorization": "{\"expression\":\"\\"sk_test_atNy_c2ljMj7jvsdM1yWYJZioSTdYzX51S2Uw0g_Fzo\\"\",\"format\":\"cel\"}",
  "allowed_tools": [
    "list_pica_integrations",
    "search_pica_platform_actions",
    "get_pica_action_knowledge",
    "execute_pica_action"
  ],
  "require_approval": "always"
})
mcp2 = HostedMCPTool(tool_config={
  "type": "mcp",
  "server_label": "PicaEdit",
  "server_url": "https://mcp.picaos.com/mcp",
  "authorization": "{\"expression\":\"\\"sk_test_atNy_c2ljMj7jvsdM1yWYJZioSTdYzX51S2Uw0g_Fzo\\"\",\"format\":\"cel\"}",
  "allowed_tools": [
    "list_pica_integrations",
    "search_pica_platform_actions",
    "get_pica_action_knowledge",
    "execute_pica_action"
  ],
  "require_approval": "always"
})
web_search_preview = WebSearchTool(
  user_location={
    "type": "approximate",
    "country": "KZ",
    "region": None,
    "city": "Astana",
    "timezone": None
  },
  search_context_size="medium",
  filters={
    "allowed_domains": [
      "ru.wikipedia.org"
    ]
  }
)
mcp3 = HostedMCPTool(tool_config={
  "type": "mcp",
  "server_label": "Pica_Create",
  "server_url": "https://mcp.picaos.com/mcp",
  "authorization": "{\"expression\":\"\\"sk_test_atNy_c2ljMj7jvsdM1yWYJZioSTdYzX51S2Uw0g_Fzo\\"\",\"format\":\"cel\"}",
  "allowed_tools": [
    "list_pica_integrations",
    "search_pica_platform_actions",
    "get_pica_action_knowledge",
    "execute_pica_action"
  ],
  "require_approval": "always"
})
class ClassifierSchema__Entities(BaseModel):
  title: str | None
  date: str | None
  time: str | None
  query: str | None


class ClassifierSchema(BaseModel):
  intent: str
  entities: ClassifierSchema__Entities


class ClassifierContext:
  def __init__(self, workflow_input_as_text: str):
    self.workflow_input_as_text = workflow_input_as_text
def classifier_instructions(run_context: RunContextWrapper[ClassifierContext], _agent: Agent[ClassifierContext]):
  workflow_input_as_text = run_context.context.workflow_input_as_text
  return f"""Ты — классификатор намерений на русском. На входе — последняя реплика пользователя.
Верни строго JSON по схеме (без текста вокруг). Поле intent одно из:
- \"просмотр\" — показать/список/что запланировано/на сегодня/на завтра и т.п.
- \"создание\" — создай/добавь/запланируй/назначь.
- \"поиск\" — найди/поищи задачу/есть ли задача с названием ...
- \"редактирование\" — перенести/изменить/удалить/переименовать/сдвинуть.
Иначе \"другое\".
Из неструктурированного текста выдерни возможные сущности в entities (title/date/time/query).
Никаких комментариев, только JSON.
 {workflow_input_as_text}"""
classifier = Agent(
  name="classifier",
  instructions=classifier_instructions,
  model="gpt-5",
  output_type=ClassifierSchema,
  model_settings=ModelSettings(
    store=True,
    reasoning=Reasoning(
      effort="low",
      summary="auto"
    )
  )
)


class ViewContext:
  def __init__(self, input_output_text: str, input_output_parsed_intent: str):
    self.input_output_text = input_output_text
    self.input_output_parsed_intent = input_output_parsed_intent
def view_instructions(run_context: RunContextWrapper[ViewContext], _agent: Agent[ViewContext]):
  input_output_text = run_context.context.input_output_text
  input_output_parsed_intent = run_context.context.input_output_parsed_intent
  return f"""Ты — ассистент для просмотра моих задач в Google Календаре.
Задача: по запросу \" {input_output_text}\" пользователя получить и вывести список событий с ясными датой/временем.
Если период уже понятен (например, из  или {input_output_parsed_intent} из последней фразы), сразу вызывай календарь.
Если дата/период не указаны явно — вежливо уточни: \"за какой период показать — сегодня, завтра, неделя?\"
Если указаны относительные даты, интерпретируй их (сегодня/завтра/на этой неделе).
Используй инструмент Google Calendar: сначала получи события, затем выдай компактный список (маркированные строки: дата, время, название).
Если событий нет — скажи об этом и предложи создать новую задачу.
Отвечай по‑русски.

"""
view = Agent(
  name="view",
  instructions=view_instructions,
  model="gpt-5",
  tools=[
    mcp
  ],
  model_settings=ModelSettings(
    store=True,
    reasoning=Reasoning(
      effort="medium",
      summary="auto"
    )
  )
)


class SearchContext:
  def __init__(self, input_output_parsed_intent: str, input_output_text: str):
    self.input_output_parsed_intent = input_output_parsed_intent
    self.input_output_text = input_output_text
def search_instructions(run_context: RunContextWrapper[SearchContext], _agent: Agent[SearchContext]):
  input_output_parsed_intent = run_context.context.input_output_parsed_intent
  input_output_text = run_context.context.input_output_text
  return f"""Ты — ассистент поиска задач в Google Календаре.
Если есть  {input_output_parsed_intent} или {input_output_parsed_intent}, ищи по этим ключам.
Если ключ не указан — спроси у пользователя строку поиска.
Если найдено несколько совпадений — выведи нумерованный список с датой/временем и попроси выбрать номер.
Когда выбран один элемент — покажи его детали (название, дата/время, описание, участники).
Отвечай по‑русски.
 {input_output_text}"""
search = Agent(
  name="search",
  instructions=search_instructions,
  model="gpt-5",
  tools=[
    mcp1
  ],
  model_settings=ModelSettings(
    store=True,
    reasoning=Reasoning(
      effort="medium",
      summary="auto"
    )
  )
)


class EditorContext:
  def __init__(self, input_output_text: str):
    self.input_output_text = input_output_text
def editor_instructions(run_context: RunContextWrapper[EditorContext], _agent: Agent[EditorContext]):
  input_output_text = run_context.context.input_output_text
  return f"""Ты — ассистент редактирования задач в Google Календаре.

1) Определи, что именно надо изменить (время/дату/название/описание/удаление). Если непонятно — уточни.
2) Найди нужную задачу по названию/датам (или через список + выбор номера).
3) Перед применением изменений коротко подтверди (\"Перенести 'Название' на 29 окт 15:00?\").
4) Примени изменения через календарь и выдай подтверждение.
Удаление всегда спрашивай с подтверждением.
Отвечай по‑русски.
 {input_output_text}"""
editor = Agent(
  name="editor",
  instructions=editor_instructions,
  model="gpt-5",
  tools=[
    mcp2
  ],
  model_settings=ModelSettings(
    store=True,
    reasoning=Reasoning(
      effort="low",
      summary="auto"
    )
  )
)


class CreateContext:
  def __init__(self, input_output_text: str):
    self.input_output_text = input_output_text
def create_instructions(run_context: RunContextWrapper[CreateContext], _agent: Agent[CreateContext]):
  input_output_text = run_context.context.input_output_text
  return f"""Ты — ассистент создания задач в Google Календаре.
Шаги:
1) Собери недостающие поля: название (обязательно), дата, время (и длительность, если задана).
2) Спроси: \"Добавить ли краткую справку из Википедии в описание задачи?\" 
   - Если пользователь согласится — используй Web search, найди статью на ru.wikipedia.org по теме задачи (обычно по названию или ключевой фразе), извлеки 2–3 предложения сути.
   - Покажи эту выжимку пользователю и включи её в описание создаваемого события (с пометкой \"Источник: Википедия\").
3) Создай событие в календаре с указанными полями и, если надо, с добавленной выжимкой в описании.
4) Подтверди создание: дата/время/название и наличие справки.
Всегда отвечай по‑русски.
 {input_output_text}"""
create = Agent(
  name="create",
  instructions=create_instructions,
  model="gpt-5",
  tools=[
    web_search_preview,
    mcp3
  ],
  model_settings=ModelSettings(
    store=True,
    reasoning=Reasoning(
      effort="low",
      summary="auto"
    )
  )
)


fallback = Agent(
  name="Fallback",
  instructions="""Я ассистент по задачам и календарю: могу показать, найти, создать или отредактировать задачу. 
Сформулируй, пожалуйста, что нужно сделать (например: \"что у меня на завтра\" / \"создай задачу на пятницу 10:00\").
""",
  model="gpt-5",
  model_settings=ModelSettings(
    store=True,
    reasoning=Reasoning(
      effort="low",
      summary="auto"
    )
  )
)


class WorkflowInput(BaseModel):
  input_as_text: str


# Main code entrypoint
async def run_workflow(workflow_input: WorkflowInput):
  with trace("Agent builder workflow"):
    workflow = workflow_input.model_dump()
    conversation_history: list[TResponseInputItem] = [
      {
        "role": "user",
        "content": [
          {
            "type": "input_text",
            "text": workflow["input_as_text"]
          }
        ]
      }
    ]
    classifier_result_temp = await Runner.run(
      classifier,
      input=[
        *conversation_history
      ],
      run_config=RunConfig(trace_metadata={
        "__trace_source__": "agent-builder"
      }),
      context=ClassifierContext(workflow_input_as_text=workflow["input_as_text"])
    )

    conversation_history.extend([item.to_input_item() for item in classifier_result_temp.new_items])

    classifier_result = {
      "output_text": classifier_result_temp.final_output.json(),
      "output_parsed": classifier_result_temp.final_output.model_dump()
    }
    if classifier_result["output_text"] == "просмотр":
      view_result_temp = await Runner.run(
        view,
        input=[
          *conversation_history
        ],
        run_config=RunConfig(trace_metadata={
          "__trace_source__": "agent-builder"
        }),
        context=ViewContext(input_output_text=classifier_result["output_text"], input_output_parsed_intent=classifier_result["output_parsed"]["intent"])
      )

      conversation_history.extend([item.to_input_item() for item in view_result_temp.new_items])

      view_result = {
        "output_text": view_result_temp.final_output_as(str)
      }
      return view_result
    elif classifier_result["output_parsed"]["intent"] == "создание":
      create_result_temp = await Runner.run(
        create,
        input=[
          *conversation_history
        ],
        run_config=RunConfig(trace_metadata={
          "__trace_source__": "agent-builder"
        }),
        context=CreateContext(input_output_text=classifier_result["output_text"])
      )

      conversation_history.extend([item.to_input_item() for item in create_result_temp.new_items])

      create_result = {
        "output_text": create_result_temp.final_output_as(str)
      }
      return create_result
    elif classifier_result["output_parsed"]["intent"] == "поиск":
      search_result_temp = await Runner.run(
        search,
        input=[
          *conversation_history
        ],
        run_config=RunConfig(trace_metadata={
          "__trace_source__": "agent-builder"
        }),
        context=SearchContext(input_output_parsed_intent=classifier_result["output_parsed"]["intent"], input_output_text=classifier_result["output_text"])
      )

      conversation_history.extend([item.to_input_item() for item in search_result_temp.new_items])

      search_result = {
        "output_text": search_result_temp.final_output_as(str)
      }
      return search_result
    elif classifier_result["output_parsed"]["intent"] == "редактирование":
      editor_result_temp = await Runner.run(
        editor,
        input=[
          *conversation_history
        ],
        run_config=RunConfig(trace_metadata={
          "__trace_source__": "agent-builder"
        }),
        context=EditorContext(input_output_text=classifier_result["output_text"])
      )

      conversation_history.extend([item.to_input_item() for item in editor_result_temp.new_items])

      editor_result = {
        "output_text": editor_result_temp.final_output_as(str)
      }
      return editor_result
    else:
      fallback_result_temp = await Runner.run(
        fallback,
        input=[
          *conversation_history
        ],
        run_config=RunConfig(trace_metadata={
          "__trace_source__": "agent-builder"
        })
      )

      conversation_history.extend([item.to_input_item() for item in fallback_result_temp.new_items])

      fallback_result = {
        "output_text": fallback_result_temp.final_output_as(str)
      }
      return fallback_result
