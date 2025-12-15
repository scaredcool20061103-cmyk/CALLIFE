import os
import google.generativeai as genai
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from lunar_python import Solar

# --- 設定 ---
# 為了安全，API Key 建議從環境變數讀取
# 如果你在本機測試，可以暫時把 os.environ.get(...) 換成 "你的_KEY"
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") 
genai.configure(api_key=GEMINI_API_KEY)

app = FastAPI()

# 允許跨域請求 (讓前端網頁可以呼叫這個 API)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # 生產環境建議改成你的前端網址
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class BaziRequest(BaseModel):
    year: int
    month: int
    day: int
    hour: int
    gender: str = "男" # "男" or "女"

def analyze_with_gemini(chart_data, gender):
    """呼叫 Gemini 進行解盤"""
    model = genai.GenerativeModel('gemini-1.5-flash')
    
    prompt = f"""
    你是一位精通「五行派」八字與現代金融趨勢的命理分析師。
    請根據以下命盤，為這位{gender}性用戶生成一份「人生 K 線分析報告」。

    【命盤資訊】
    - 出生：{chart_data['solar']}
    - 八字：{chart_data['bazi']['year']} / {chart_data['bazi']['month']} / {chart_data['bazi']['day']} / {chart_data['bazi']['hour']}
    - 當前大運：{chart_data['current_luck']}

    【分析要求】
    1. **核心格局**：用簡短的金融術語形容他的命格（例如：價值投資型、高波動成長型）。
    2. **五行強弱**：分析五行流通中的「病藥」與「喜用」。
    3. **趨勢預測**：針對事業與財運，指出未來 3 年的走勢（牛市或熊市）。
    4. **操作建議**：給出 3 點具體的人生操作建議。
    
    請用 Markdown 格式輸出，語氣要專業、冷靜且帶有洞察力。
    """
    
    response = model.generate_content(prompt)
    return response.text

@app.post("/api/analyze")
async def calculate_and_analyze(req: BaziRequest):
    try:
        # 1. 精準排盤 (數學運算)
        solar = Solar.fromYmdHms(req.year, req.month, req.day, req.hour, 0, 0)
        lunar = solar.getLunar()
        bazi = lunar.getEightChar()
        
        # 簡單計算大運 (這裡取第一步大運做示範)
        yun = bazi.getYun(1 if req.gender == "男" else 0)
        da_yun_arr = yun.getDaYun()
        current_luck = f"{da_yun_arr[0].getGanZhi()}運 (起運{da_yun_arr[0].getStartYear()}年)"

        chart_data = {
            "solar": f"{req.year}-{req.month}-{req.day} {req.hour}:00",
            "bazi": {
                "year": bazi.getYear(),
                "month": bazi.getMonth(),
                "day": bazi.getDay(),
                "hour": bazi.getTime()
            },
            "current_luck": current_luck
        }

        # 2. 呼叫 AI 進行分析
        if not GEMINI_API_KEY:
            ai_analysis = "錯誤：未設定 API Key，無法進行 AI 分析。"
        else:
            ai_analysis = analyze_with_gemini(chart_data, req.gender)

        # 3. 回傳完整資料
        return {
            "chart": chart_data,
            "analysis": ai_analysis
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))