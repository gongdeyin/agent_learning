"""
第2周 Day 5-7：并行工具调用
============================
目标：用 asyncio 并行执行多个独立的工具调用

一次请求可能触发多个 tool_calls（如同时查北京和上海天气）。
这些调用互不依赖，可以并行执行。

JS 类比：asyncio.gather() = Promise.all()
Java 类比：asyncio.gather() = CompletableFuture.allOf()

Run: python week-02-function-calling/day05-07/parallel_tools.py
"""
import asyncio, os, json, sys
from openai import OpenAI
from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../day01-02'))
from tool_schema import TOOLS, TOOL_MAP

load_dotenv()
base_url=os.getenv("DEEPSEEK_BASE_URL")
model=os.getenv("DEEPSEEK_MODEL")
api_key=os.getenv("DEEPSEEK_API_KEY")
client = OpenAI(
    api_key=api_key,
    base_url=base_url
)

async def execute_tool_async(name,args:dict)->dict:
    await asyncio.sleep(0.1)
    func=TOOL_MAP.get(name)
    if not func:
        result = f"未知工具: {name}"
    else:
        result=func(**args)
    print(f"正在调用工具：{func} {args} -> {result}")
    return {"name":name,"args":args,"result":result}    

async def execute_parallel(tool_calls:list)->list[dict]:
    tasks=[execute_tool_async(tc.function.name,json.loads(tc.function.arguments)) for tc in tool_calls]
    return await asyncio.gather(*tasks)

async def agent_with_parallel(user_input:str)->str:
    messages=[{"role":"user","content":user_input}]
    for i in range(10):
        response=client.chat.completions.create(
        model=model,
        messages=messages,
        tools=TOOLS,
        stream=False,
        max_tokens=1024,
        temperature=0.1
        )

        msg=response.choices[0].message
        if not hasattr(msg,"tool_calls") or not msg.tool_calls:
            return f"最终回答：\n{msg.content}"

        messages.append(msg)
        print(f"第{i+1}轮 工具调用链：")
        for tc in msg.tool_calls:
            print(f"{tc.function.name} {tc.function.arguments}")
        results=await execute_parallel(msg.tool_calls)
        for tc,r in zip(msg.tool_calls,results):
            messages.append({"role":"tool","tool_call_id":tc.id,"content":r["result"]})  
    return "超时"


if __name__ == "__main__":
    print("并行工具调用演示（同时查两个城市天气）：")
    result=asyncio.run(agent_with_parallel("杭州，上海，北京天气如何？如果降温 5 度是多少度？"))
    print(f"\n{result}")




        



