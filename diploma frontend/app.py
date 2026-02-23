import streamlit as st
import pandas as pd
import sqlite3
from pathlib import Path
from PIL import Image

st.set_page_config(page_title="Antiterror Dashboard", layout="wide", page_icon="🛡️")

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "antiterror.db"
BAGS_DIR = BASE_DIR / "storage" / "bags"

def get_db_data():
    if not DB_PATH.exists():
        return None, "Файл базы данных не найден"
    
    try:
        with sqlite3.connect(DB_PATH) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            all_tables = [t[0] for t in cursor.fetchall() if t[0] != 'sqlite_sequence']
            
            if not all_tables:
                return None, "В базе нет таблиц"
            
            target = 'identities' if 'identities' in all_tables else all_tables[0]
            df = pd.read_sql(f"SELECT * FROM {target} ORDER BY ROWID DESC LIMIT 100", conn)
            
            time_cols = [c for c in df.columns if 'seen' in c.lower() or 'time' in c.lower()]
            for col in time_cols:
                try:
                    df[col] = pd.to_datetime(df[col], unit='s').dt.strftime('%d.%m %H:%M:%S')
                except:
                    pass 
            
            return df, None
    except Exception as e:
        return None, str(e)

st.markdown("<h1 style='text-align: center;'> Antiterror Monitoring System</h1>", unsafe_allow_html=True)

data, error = get_db_data()

if error:
    st.error(f"Ошибка подключения: {error}")
else:
    m1, m2, m3 = st.columns(3)
    m1.metric("Событий в базе", len(data) if data is not None else 0)
    m2.metric("Статус", "ONLINE", delta="Система активна")
    m3.metric("Источник", "Webcam 0")

    st.divider()

    col_table, col_preview = st.columns([0.6, 0.4])

    if data is not None and not data.empty:
        with col_table:
            st.subheader("Журнал активности")
            st.dataframe(data, use_container_width=True, hide_index=True)

        with col_preview:
            st.subheader("Последний объект")

            bag_id_col = next((c for c in data.columns if 'bag' in c.lower() or 'id' in c.lower()), None)
            
            if bag_id_col:
                raw_id = str(data.iloc[0][bag_id_col])
                clean_id = raw_id.replace("B_", "").replace(".jpg", "")

                variants = [f"{raw_id}", f"{raw_id}.jpg", f"B_{clean_id}.jpg", f"{clean_id}.jpg"]
                img_file = None
                
                for v in variants:
                    if (BAGS_DIR / v).exists():
                        img_file = BAGS_DIR / v
                        break
                
                if img_file:
                    st.image(Image.open(img_file), caption=f"ID объекта: {raw_id}", use_container_width=True)
                    if 'status' in data.columns:
                        current_status = data.iloc[0]['status']
                        if current_status == 'abandoned' or current_status == 'danger':
                            st.error(f"КРИТИЧЕСКИЙ СТАТУС: {current_status}")
                        else:
                            st.info(f"Текущий статус: {current_status}")
                else:
                    st.warning(f"Ожидание фото для {raw_id}...")
                    st.caption(f"Проверьте папку: {BAGS_DIR}")
    else:
        st.info("База пуста. Запустите основной скрипт и покажите сумку камере!")

st.divider()
if st.button("Обновить данные"):
    st.rerun()