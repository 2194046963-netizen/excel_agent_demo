import requests
import pandas as pd
import matplotlib.pyplot as plt
import io
import traceback
import os

# ================== ⚠️ 这里必须修改 ==================
import streamlit as st

# 这一行代码的意思是：去名为 DEEPSEEK_API_KEY 的环境变量里找密码
API_KEY = st.secrets["DEEPSEEK_API_KEY"]
# 请把这里换成你文件夹里真实的 Excel 名字
FILE_NAME = "工资表.xlsx"  
# ====================================================

# 如果没有文件，自动造一个（防止报错）
if not os.path.exists(FILE_NAME):
    print(f"⚠️ 没找到 {FILE_NAME}，正在自动生成测试数据...")
    df_test = pd.DataFrame({
        '姓名': ['张三', '李四', '王五', '赵六'],
        '部门': ['销售', '技术', '技术', '销售'],
        '工资': [5000, 12000, 13000, 6000],
        '奖金': [1000, 2000, 2500, 800]
    })
    df_test.to_excel(FILE_NAME, index=False)
    print("✅ 测试文件已生成！")

# 全局配置
url = "https://api.siliconflow.cn/v1/chat/completions"
headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

def call_llm(messages):
    """调用大模型的函数"""
    data = {
        "model": "deepseek-ai/DeepSeek-V3", # 如果报错，可以尝试换 deepseek-ai/DeepSeek-V2.5
        "messages": messages,
        "stream": False,
        "temperature": 0.1
    }
    try:
        resp = requests.post(url, headers=headers, json=data)
        return resp.json()['choices'][0]['message']['content']
    except Exception as e:
        return f"API报错: {e}"

def clean_code(text):
    """把AI的废话去掉，只留代码"""
    if "```python" in text:
        text = text.split("```python")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]
    return text.strip()

def run_analysis(user_query):
    """核心逻辑：带自动修复功能"""
    
    # 1. 重新读取数据（保证最新）
    df = pd.read_excel(FILE_NAME)
    columns = list(df.columns)
    data_sample = df.head(3).to_string()
    
    # 2. 初始提示词
    system_prompt = f"""
    你是一个Python数据专家。内存中已有dataframe变量 `df`。
    【数据信息】：列名 {columns}。前3行：\n{data_sample}
    【严格要求】：
    1. 直接使用变量 `df`。
    2. 如果需要画图，创建一个 `plt.figure()`，画完后**不要**写 plt.show()。
    3. 如果是计算，请 print() 结果。
    4. 只输出代码。
    """
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_query}
    ]
    
    print(f"🤖 正在思考: {user_query} ...")
    
    # === 自动修复循环 (Self-Healing Loop) ===
    max_retries = 3
    last_error = ""
    
    for i in range(max_retries):
        # A. 让AI写代码
        ai_response = call_llm(messages)
        code = clean_code(ai_response)
        
        try:
            # B. 准备执行环境
            # 这里的 buffer 是为了捕获 print 的输出
            from io import StringIO
            import sys
            
            captured_output = StringIO()          # 建立一个“捕手”
            original_stdout = sys.stdout          # 记住原来的输出通道
            sys.stdout = captured_output          # 把输出通道接到“捕手”上
            
            local_vars = {"df": df, "pd": pd, "plt": plt}
            
            # C. 执行代码！
            exec(code, local_vars)
            
            # D. 恢复输出通道
            sys.stdout = original_stdout
            output_text = captured_output.getvalue()
            
            print(f"✅ 第 {i+1} 次尝试成功！")
            return {"success": True, "output": output_text, "code": code}
            
        except Exception as e:
            # 恢复输出通道（防止报错后回不来）
            sys.stdout = original_stdout
            last_error = traceback.format_exc()
            print(f"❌ 第 {i+1} 次报错: {e}")
            print("🔄 AI正在尝试自我修复...")
            
            # E. 把错误扔回给AI
            error_msg = f"你写的代码报错了:\n{e}\n请修正代码。"
            messages.append({"role": "assistant", "content": code})
            messages.append({"role": "user", "content": error_msg})
    
    return {"success": False, "error": last_error}

# === 如果直接运行这个文件，进入测试模式 ===
if __name__ == "__main__":
    q = input("请输入测试指令: ")
    res = run_analysis(q)
    print("\n-------- 最终结果 --------")
    print(res.get("output") if res["success"] else res.get("error"))