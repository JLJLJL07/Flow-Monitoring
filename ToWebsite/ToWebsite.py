import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# --- Simulation Function ---
def generate_timeseries(
    initial_volume,
    inflow_avg,
    bw_avg_flow,
    outflow_1,
    monitor_period,
    time_step,
    bw_interval,
    bw_duration,
    bw_op_duration,
    active_uf_number,
    inflow_pk,
    bw_pk_flow,
    min_v,
    day_length=1440,
    peak_start_rel=1320,
    peak_end_rel=1440
):

    inflow_avg_bw = inflow_avg / active_uf_number
    inflow_pk_bw = inflow_pk / active_uf_number

    time = np.arange(0, monitor_period + time_step, time_step)
    n_rows = len(time)

    inflow = np.full(n_rows, inflow_avg)
    bw = np.zeros(n_rows)
    outflow = np.full(n_rows, outflow_1)
    store_volume = np.zeros(n_rows)

    uf_offsets = [6 + (i * bw_op_duration) for i in range(active_uf_number)]
    next_bw_start = uf_offsets.copy()

    for t_idx, t in enumerate(time):
        time_in_day = t % day_length

        if peak_start_rel <= time_in_day < peak_end_rel:
            current_inflow = inflow_pk
            current_inflow_bw = inflow_pk_bw
            current_bw_flow = bw_pk_flow
        else:
            current_inflow = inflow_avg
            current_inflow_bw = inflow_avg_bw
            current_bw_flow = bw_avg_flow

        inflow[t_idx] = current_inflow

        if any((t_idx - k >= 0) and (bw[t_idx - k] > 0) for k in range(bw_op_duration)):
            inflow[t_idx] = current_inflow_bw

        if t_idx > 0:
            for uf in range(active_uf_number):
                if t >= next_bw_start[uf]:
                    bw[t_idx] += current_bw_flow * (bw_duration / time_step)
                    end_idx = min(t_idx + bw_op_duration, n_rows)
                    inflow[t_idx:end_idx] = current_inflow_bw
                    bw[t_idx + 1:end_idx] = 0
                    next_bw_start[uf] += bw_interval + bw_op_duration
                    break

    for i in range(n_rows):
        if i == 0:
            store_volume[i] = initial_volume
            inflow[i] = 0
            bw[i] = 0
            outflow[i] = 0
        else:
            if store_volume[i-1] < min_v:
                outflow[i] = 0
            store_volume[i] = store_volume[i - 1] + inflow[i] - bw[i] - outflow[i]

    df = pd.DataFrame({
        "Time (min)": time,
        "Inflow (gal)": inflow,
        "BW (gal)": bw,
        "Outflow (gal)": outflow,
        "Store Volume (gal)": store_volume
    })

    return df

# --- Streamlit App ---
st.title("UF Production Simulation")

st.sidebar.header("Simulation Parameters")
initial_volume = st.sidebar.number_input("Initial Volume (gal)", value=26600)
inflow_avg = st.sidebar.number_input("Average Inflow (gal)", value=1306)
bw_avg_flow = st.sidebar.number_input("Average BW Flow (gal)", value=979)
outflow_1 = st.sidebar.number_input("Outflow (gal)", value=1104)
monitor_period = st.sidebar.number_input("Monitor Period (min)", value=10080)
time_step = st.sidebar.number_input("Time Step (min)", value=1)
bw_interval = st.sidebar.number_input("BW Interval (min)", value=20)
bw_duration = st.sidebar.number_input("BW Duration (min)", value=0.5)
bw_op_duration = st.sidebar.number_input("BW Operation Duration (min)", value=5)
active_uf_number = st.sidebar.number_input("Active UF Number", value=2)
inflow_pk = st.sidebar.number_input("Peak Inflow (gal)", value=1564)
bw_pk_flow = st.sidebar.number_input("Peak BW Flow (gal)", value=1173)
min_v = st.sidebar.number_input("Minimum Store Volume (gal)", value=20000)

if st.button("Run Simulation"):
    df = generate_timeseries(
        initial_volume ,
        inflow_avg ,
        bw_avg_flow ,
        outflow_1,
        monitor_period,
        time_step,
        bw_interval,
        bw_duration,
        bw_op_duration,
        active_uf_number,
        inflow_pk,
        bw_pk_flow,
        min_v 
    )

    st.subheader("Simulation Table")
    st.dataframe(df)

    st.subheader("Store Volume vs Time")
    fig, ax = plt.subplots(figsize=(12,5))
    ax.plot(df["Time (min)"], df["Store Volume (gal)"], linewidth=2)
    ax.set_xlabel("Time (min)")
    ax.set_ylabel("Store Volume (gal)")
    ax.grid(True)
    st.pyplot(fig)
    

