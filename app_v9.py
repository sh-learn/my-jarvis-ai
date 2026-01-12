import streamlit as st
import base64
import requests
import asyncio
import edge_tts
from duckduckgo_search import DDGS
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

# deepseek apikey sk-71f1271cecc44cceb69ceca6b345831d
# 硅基流动 apikey sk-bxskgbjigrtfdzdimltzpgyaugzqncwmvgbrdvmipijteyav



# 1. 页面设置
st.set_page_config(page_title="Jarvis Pro (Agent)", page_icon="🕵️", layout="wide")
st.title("🕵️ Jarvis Pro (V8.0 深度研究 Agent)")

# ==========================================
# 🌟 Agent 核心逻辑：深度研究模式
# ==========================================
def deep_research_agent(query, api_key):
    """
    自主规划搜索角度 -> 执行搜索 -> 整合报告
    """
    llm = ChatOpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com",
        model="deepseek-chat",
        temperature=0.3
    )
    
    # --- Step 1: 规划 (Planning) ---
    with st.status("🧠 Jarvis 正在思考研究策略...", expanded=True) as status:
        st.write("正在拆解问题...")
        
        # 让 AI 生成 3 个搜索关键词
        plan_prompt = f"""
        你是一个专业的搜索专家。用户的问题是："{query}"
        请为了回答这个问题，生成 3 个不同的、互补的搜索引擎关键词。
        只返回关键词，用英文逗号分隔，不要有其他废话。
        例如：deepseek features, chatgpt features, deepseek vs chatgpt comparison
        """
        response = llm.invoke(plan_prompt).content
        search_queries = [q.strip() for q in response.split(",")]
        
        st.write(f"✅ 制定计划: 准备从以下角度切入:\n- {search_queries[0]}\n- {search_queries[1]}\n- {search_queries[2]}")
        
        # --- Step 2: 执行 (Action) ---
        status.update(label="🔍 正在全网搜集情报...", state="running")
        all_context = ""
        
        for q in search_queries[:3]: # 限制最多3个，防止太慢
            st.write(f"🔍 正在搜索: {q} ...")
            try:
                with DDGS() as ddgs:
                    # 每次搜索取前 2 条
                    results = list(ddgs.text(q, max_results=2))
                    for res in results:
                        all_context += f"【来源: {q}】\n标题: {res['title']}\n摘要: {res['body']}\n链接: {res['href']}\n\n"
            except Exception as e:
                st.write(f"⚠️ 搜索 {q} 失败: {e}")
        
        st.write("✅ 情报搜集完成！")
        status.update(label="📝 正在撰写深度报告...", state="running")

        # --- Step 3: 整合 (Synthesize) ---
        final_prompt = f"""
        你是一个资深分析师。请根据以下搜集到的多维度信息，回答用户的问题："{query}"
        
        【搜集到的情报】：
        {all_context}
        
        要求：
        1. 必须引用情报中的具体数据或观点。
        2. 结构清晰，分点论述。
        3. 在文末列出参考链接。
        """
        
        final_response = llm.stream(final_prompt)
        return final_response

# ==========================================
# 辅助函数 (简化版，保留核心功能)
# ==========================================
def generate_image(prompt, api_key):
    url = "https://api.siliconflow.cn/v1/images/generations"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"model": "Qwen/Qwen-Image", "prompt": prompt, "image_size": "1328x1328"}
    try:
        res = requests.post(url, json=payload, headers=headers, timeout=30)
        return res.json()['data'][0]['url'] if res.status_code == 200 else None
    except: return None

def encode_image(uploaded_file):
    return base64.b64encode(uploaded_file.getvalue()).decode('utf-8')

# ==========================================
# 侧边栏
# ==========================================
with st.sidebar:
    st.header("🧠 大脑配置")
    api_key = st.text_input("DeepSeek Key", type="password")
    silicon_key = st.text_input("SiliconFlow Key", type="password")
    
    st.divider()
    # 🌟 模式选择
    mode = st.radio("选择模式", ["💬 普通对话", "🕵️ 深度研究 (Agent)", "🎨 创意绘画"])
    
    uploaded_image = st.file_uploader("👁️ 视觉输入", type=["jpg", "png"])
    if st.button("🗑️ 清空历史"):
        st.session_state.messages = []
        st.rerun()

# ==========================================
# 主逻辑
# ==========================================
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        content = msg["content"]
        if msg.get("type") == "image": st.image(content)
        else: st.markdown(content)

if prompt := st.chat_input("请输入指令..."):
    if not api_key: st.info("请先填入 DeepSeek Key"); st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
        if uploaded_image: st.image(uploaded_image, width=200)

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""
        
        try:
            # === 🕵️ 模式 1: 深度研究 Agent ===
            if mode == "🕵️ 深度研究 (Agent)" and not uploaded_image:
                # 直接调用上面的 Agent 函数
                stream = deep_research_agent(prompt, api_key)
                for chunk in stream:
                    full_response += chunk.content
                    placeholder.markdown(full_response + "▌")
                placeholder.markdown(full_response)
            
            # === 🎨 模式 2: 创意绘画 ===
            elif mode == "🎨 创意绘画" and not uploaded_image:
                if not silicon_key: st.error("绘画需要 SiliconFlow Key"); st.stop()
                
                # 翻译 prompt 为英文
                trans_llm = ChatOpenAI(api_key=api_key, base_url="https://api.deepseek.com", model="deepseek-chat")
                draw_prompt = trans_llm.invoke(f"Translate this to a detailed English image prompt: {prompt}").content
                
                st.info(f"🎨 正在绘制: {draw_prompt}")
                img_url = generate_image(draw_prompt, silicon_key)
                if img_url:
                    placeholder.empty()
                    st.image(img_url)
                    st.session_state.messages.append({"role": "assistant", "content": img_url, "type": "image"})
                    st.stop() # 绘画模式不需要存文本
                else:
                    full_response = "绘图失败，请检查 Key。"
            
            # === 💬 模式 3: 普通对话 / 视觉模式 ===
            else:
                # (这里保留之前的视觉 + 普通对话逻辑)
                if uploaded_image and silicon_key:
                    llm = ChatOpenAI(api_key=silicon_key, base_url="https://api.siliconflow.cn/v1", model="Qwen/Qwen2-VL-72B-Instruct", temperature=0.1)
                    base64_img = encode_image(uploaded_image)
                    msg = HumanMessage(content=[{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_img}"}}])
                    full_response = llm.invoke([msg]).content
                else:
                    llm = ChatOpenAI(api_key=api_key, base_url="https://api.deepseek.com", model="deepseek-chat")
                    chunks = llm.stream(prompt)
                    for chunk in chunks:
                        full_response += chunk.content
                        placeholder.markdown(full_response + "▌")
                placeholder.markdown(full_response)

            # 存入历史
            if full_response:
                st.session_state.messages.append({"role": "assistant", "content": full_response})

        except Exception as e:
            st.error(f"Error: {e}")