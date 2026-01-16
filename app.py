import streamlit as st
import matplotlib.pyplot as plt
from agent_core import run_analysis # 引入刚才写好的核心引擎

# 页面标题
st.set_page_config(page_title="AI 数据分析助手", page_icon="📊")
st.title("📊 你的私人 AI 数据分析师")

# 侧边栏
with st.sidebar:
    st.write("### 使用说明")
    st.write("1. 确保文件夹里有 `工资表.xlsx`")
    st.write("2. 在右侧输入你想问的问题")
    st.write("3. AI 会自动写代码并修复错误")

# 聊天界面
if "messages" not in st.session_state:
    st.session_state.messages = []

# 展示历史记录
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 接收用户输入
user_input = st.chat_input("请输入指令，例如：画出各部门的平均工资")

if user_input:
    # 1. 显示用户的话
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # 2. AI 开始干活
    with st.chat_message("assistant"):
        with st.status("🤖 AI 正在思考与编程...", expanded=True) as status:
            st.write("正在分析 Excel 结构...")
            
            # 调用我们在 agent_core.py 里写的函数
            result = run_analysis(user_input)
            
            if result["success"]:
                st.write("✅ 代码执行成功！")
                status.update(label="分析完成", state="complete", expanded=False)
                
                # 展示文字结果
                if result["output"]:
                    st.text(result["output"])
                    st.session_state.messages.append({"role": "assistant", "content": result["output"]})
                
                # 展示图片结果 (如果 matplotlib 画了图)
                if plt.get_fignums():
                    st.pyplot(plt)
                    plt.clf() # 清空画布
                    st.session_state.messages.append({"role": "assistant", "content": "[图表已生成]"})
                
                # 展示代码（可选，显得专业）
                with st.expander("查看 AI 生成的代码"):
                    st.code(result["code"], language='python')
                    
            else:
                status.update(label="分析失败", state="error")
                st.error("抱歉，尝试了3次都没修好代码。报错信息如下：")
                st.error(result["error"])