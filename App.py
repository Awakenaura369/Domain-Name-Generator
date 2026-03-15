import streamlit as st
import requests
import whois
from datetime import datetime
import time

# تهيئة الصفحة
st.set_page_config(
    page_title="Domain Name Generator",
    page_icon="🌐",
    layout="wide"
)

# عنوان التطبيق
st.title("🌐 Domain Name Generator & Analyzer")
st.markdown("---")

# Sidebar للإعدادات
with st.sidebar:
    st.header("⚙️ الإعدادات")
    
    # قراءة مفتاح Groq من secrets
    groq_api_key = st.secrets.get("GROQ_API_KEY", None)
    
    if not groq_api_key:
        st.error("❌ GROQ_API_KEY غير موجود في secrets.toml")
        st.info("أضف المفتاح في .streamlit/secrets.toml")
        
        # نموذج لإدخال المفتاح يدوياً
        groq_api_key = st.text_input("أو أدخل مفتاح Groq هنا:", type="password")
    
    st.markdown("---")
    st.markdown("### 📊 خيارات التوليد")
    num_suggestions = st.slider("عدد الاقتراحات", 5, 20, 10)
    check_availability = st.checkbox("فحص التوفر", value=True)
    
    st.markdown("---")
    st.markdown("### ℹ️ معلومات")
    st.markdown("""
    هذا التطبيق يستخدم:
    - **Groq API** لتوليد الأسماء
    - **python-whois** لفحص التوفر
    - **Streamlit** للواجهة
    """)

# الدوال الرئيسية
@st.cache_data(ttl=3600)
def generate_domain_names(keyword, num_suggestions, api_key):
    """
    توليد أسماء النطاقات باستخدام Groq API
    """
    if not api_key:
        return None, "مفتاح API غير موجود"
    
    prompt = f"""Generate {num_suggestions} creative, short domain name ideas for the keyword: "{keyword}".
    
    Requirements:
    - Short names (under 12 characters)
    - .com extension (but don't include .com in the name)
    - Mix of: keyword + suffix, compound words, creative spellings
    - Professional and brandable names
    - Suitable for businesses
    - No hyphens or numbers if possible
    
    Return ONLY the list of names, one per line, no explanations, no numbers."""
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "mixtral-8x7b-32768",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.8,
        "max_tokens": 500
    }
    
    try:
        with st.spinner("🤔 جاري توليد الأسماء..."):
            response = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers=headers,
                json=data,
                timeout=30
            )
        
        if response.status_code == 200:
            result = response.json()
            content = result['choices'][0]['message']['content'].strip()
            names = [name.strip() for name in content.split('\n') if name.strip()]
            return names, None
        else:
            return None, f"خطأ في API: {response.status_code}"
            
    except Exception as e:
        return None, f"خطأ: {str(e)}"

def check_domain_availability(domain_name):
    """
    فحص توفر الدومين
    """
    try:
        w = whois.whois(domain_name)
        if w.status is None:
            return True, "✅ متاح"
        else:
            # بعض الدومينات تكون محجوزة لكن بدون موقع
            if isinstance(w.status, list):
                status_str = ', '.join(w.status)
            else:
                status_str = str(w.status)
            return False, f"❌ محجوز ({status_str[:50]}...)"
    except Exception as e:
        # إذا طلع خطأ، غالباً الدومين متاح
        if "No match" in str(e) or "NOT FOUND" in str(e):
            return True, "✅ متاح"
        else:
            return False, f"⚠️ غير معروف ({str(e)[:50]})"

def evaluate_domain_value(domain_name):
    """
    تقييم القيمة التجارية للدومين
    """
    score = 0
    details = []
    
    # الطول (كلما كان أقصر كلما كان أفضل)
    length = len(domain_name)
    if length < 6:
        score += 5
        details.append("ممتاز: قصير جداً")
    elif length < 8:
        score += 4
        details.append("جيد: قصير")
    elif length < 10:
        score += 3
        details.append("متوسط: طول مناسب")
    elif length < 12:
        score += 2
        details.append("مقبول: طويل نوعاً ما")
    else:
        score += 1
        details.append("ضعيف: طويل جداً")
    
    # وجود أرقام
    if any(char.isdigit() for char in domain_name):
        score -= 1
        details.append("سيء: يحتوي على أرقام")
    
    # وجود شرطة
    if '-' in domain_name:
        score -= 2
        details.append("سيء جداً: يحتوي على شرطة")
    
    # سهولة النطق (تقدير بسيط)
    vowels = sum(1 for char in domain_name if char.lower() in 'aeiou')
    if vowels >= 2:
        score += 1
        details.append("جيد: سهل النطق")
    
    # تنتهي بحرف علة
    if domain_name[-1].lower() in 'aeiouy':
        score += 1
        details.append("جيد: تنتهي بحرف علة")
    
    return score, details

# الواجهة الرئيسية
col1, col2 = st.columns([2, 1])

with col1:
    keyword = st.text_input(
        "🔑 أدخل الكلمة المفتاحية:",
        placeholder="مثال: metal, pet, tech, auto...",
        help="اكتب الكلمة التي تريد توليد أسماء بناءً عليها"
    )

with col2:
    st.markdown("### 🎯")
    generate_btn = st.button("🚀 توليد الأسماء", type="primary", use_container_width=True)

if generate_btn and keyword:
    if not groq_api_key:
        st.error("⚠️ مفتاح Groq API مطلوب! أضفه في secrets.toml أو أدخله يدوياً")
        st.stop()
    
    # توليد الأسماء
    names, error = generate_domain_names(keyword, num_suggestions, groq_api_key)
    
    if error:
        st.error(f"⚠️ {error}")
        st.stop()
    
    if not names:
        st.warning("لم يتم توليد أي أسماء. حاول مرة أخرى.")
        st.stop()
    
    # عرض النتائج
    st.markdown("---")
    st.markdown(f"### 📋 النتائج ({len(names)} اسم)")
    
    # تحضير البيانات للعرض
    domains_data = []
    progress_bar = st.progress(0)
    
    for i, name in enumerate(names):
        domain = f"{name.lower().replace(' ', '')}.com"
        
        if check_availability:
            status, status_text = check_domain_availability(domain)
            time.sleep(0.5)  # تأخير بسيط تجنباً للحظر
        else:
            status, status_text = None, "لم يتم الفحص"
        
        if status is None or status:  # متاح أو لم نفحصه
            score, details = evaluate_domain_value(name)
            domains_data.append({
                'name': name,
                'domain': domain,
                'available': status,
                'status': status_text,
                'score': score,
                'details': details
            })
        
        progress_bar.progress((i + 1) / len(names))
    
    # ترتيب النتائج حسب القيمة
    domains_data.sort(key=lambda x: x['score'], reverse=True)
    
    # عرض النتائج في جدول
    for i, domain in enumerate(domains_data, 1):
        with st.container():
            col1, col2, col3, col4 = st.columns([1, 3, 2, 2])
            
            with col1:
                st.markdown(f"**#{i}**")
            
            with col2:
                st.markdown(f"**{domain['domain']}**")
                if domain['details']:
                    with st.expander("ℹ️ تفاصيل التقييم"):
                        for detail in domain['details'][:3]:
                            st.markdown(f"- {detail}")
            
            with col3:
                score_stars = "⭐" * min(domain['score'], 5)
                st.markdown(f"القيمة: {score_stars}")
            
            with col4:
                if domain['available'] is True:
                    st.success("✅ متاح")
                    buy_url = f"https://www.namecheap.com/domains/registration/results/?domain={domain['domain']}"
                    st.markdown(f"[🛒 شراء]({buy_url})")
                elif domain['available'] is False:
                    st.error("❌ محجوز")
                else:
                    st.info("ℹ️ لم يفحص")
            
            st.markdown("---")

elif generate_btn and not keyword:
    st.warning("⚠️ من فضلك أدخل كلمة مفتاحية")

# Footer
st.markdown("---")
st.markdown(
    """
    <div style='text-align: center'>
        <p>🚀 تم التطوير باستخدام Streamlit + Groq</p>
    </div>
    """,
    unsafe_allow_html=True
)
