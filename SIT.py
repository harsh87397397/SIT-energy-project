import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

# ============================================================================
# PAGE CONFIGURATION
# ============================================================================
st.set_page_config(
    page_title="SIT-Vis: Spontaneous Ignition Temperature Analyzer",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# SYNTHETIC DATA GENERATION FUNCTIONS
# ============================================================================


def generate_fuel_properties():
    """
    Define base properties for each fuel.
    SIT_base: Spontaneous Ignition Temperature at 1 bar (°C)
    activation_energy: Controls how fast SIT decreases with pressure (kJ/mol)
    stoich_afr: Stoichiometric Air-Fuel Ratio (mass basis)
    """
    return {
        'Methane': {
            'SIT_base': 580,
            'activation_energy': 25,
            'stoich_afr': 17.2,
            'color': '#FF6B6B'
        },
        'Propane': {
            'SIT_base': 493,
            'activation_energy': 22,
            'stoich_afr': 15.7,
            'color': '#4ECDC4'
        },
        'n-Heptane': {
            'SIT_base': 215,
            'activation_energy': 18,
            'stoich_afr': 15.1,
            'color': '#45B7D1'
        },
        'Hydrogen': {
            'SIT_base': 585,
            'activation_energy': 30,
            'stoich_afr': 34.3,
            'color': '#FFA07A'
        }
    }


def calculate_sit_pressure_effect(fuel_props, pressure):
    """
    Calculate SIT as a function of pressure using modified Arrhenius correlation.

    Physics: Higher pressure increases molecular collision frequency, 
    lowering the activation energy barrier needed for auto-ignition.

    Formula: SIT(P) = SIT_base * exp(-k * ln(P))
    where k is derived from activation energy
    """
    SIT_base = fuel_props['SIT_base']
    Ea = fuel_props['activation_energy']

    # Pressure correction factor (empirical)
    k = Ea / 100  # Scaling factor for pressure sensitivity

    # Calculate SIT with exponential pressure dependence
    SIT = SIT_base * np.exp(-k * np.log(pressure))

    return SIT


def calculate_sit_afr_effect(fuel_props, afr_ratio):
    """
    Calculate SIT as a function of equivalence ratio (phi = 1/afr_ratio).

    Physics: Mixtures deviate from stoichiometric composition require higher
    temperatures to ignite. Creates a U-shaped curve with minimum at stoichiometry.

    Formula: SIT(φ) = SIT_min * [1 + a*(φ-1)²]
    """
    stoich_afr = fuel_props['stoich_afr']
    SIT_base = fuel_props['SIT_base']

    # Equivalence ratio (1 = stoichiometric, <1 = lean, >1 = rich)
    phi = 1 / afr_ratio

    # Minimum SIT occurs near stoichiometric (slight offset for realism)
    SIT_min = SIT_base * 0.85

    # Parabolic deviation factor
    a = 0.3  # Controls how steep the U-curve is

    SIT = SIT_min * (1 + a * (phi - 1)**2)

    return SIT


def generate_pt_diagram_data(fuel_props, num_points=100):
    """
    Generate P-T explosion diagram data.
    Returns DataFrame with Pressure and corresponding SIT boundary.
    """
    # Logarithmic pressure range from 1 to 100 bar
    pressures = np.logspace(0, 2, num_points)

    # Calculate SIT for each pressure
    temperatures = [calculate_sit_pressure_effect(
        fuel_props, p) for p in pressures]

    df = pd.DataFrame({
        'Pressure_bar': pressures,
        'Temperature_C': temperatures
    })

    return df


def generate_afr_sensitivity_data(fuel_props, pressure, num_points=50):
    """
    Generate AFR vs SIT sensitivity curve at given pressure.
    """
    # AFR ratio range (relative to stoichiometric)
    afr_ratios = np.linspace(0.5, 2.0, num_points)

    # Calculate base SIT at given pressure
    base_sit = calculate_sit_pressure_effect(fuel_props, pressure)

    # Calculate SIT for each AFR
    temperatures = []
    for afr in afr_ratios:
        sit_afr = calculate_sit_afr_effect(fuel_props, afr)
        # Combine pressure and AFR effects
        sit_combined = base_sit * (sit_afr / fuel_props['SIT_base'])
        temperatures.append(sit_combined)

    df = pd.DataFrame({
        'AFR_Ratio': afr_ratios,
        'Temperature_C': temperatures
    })

    return df


def check_safety_status(current_temp, current_pressure, fuel_props):
    """
    Determine if current operating conditions are safe.
    Returns True if SAFE, False if in AUTO-IGNITION ZONE.
    """
    sit_at_pressure = calculate_sit_pressure_effect(
        fuel_props, current_pressure)

    # Safe if operating temperature is below SIT
    return current_temp < sit_at_pressure

# ============================================================================
# MAIN APPLICATION
# ============================================================================


def main():
    # Title and description
    st.title("🔥 SIT-Vis: Spontaneous Ignition Temperature Analyzer")
    st.markdown("""
    **Visualize the auto-ignition boundaries of various fuels under different operating conditions.**
    
    This tool helps process safety engineers understand when fuel-air mixtures may spontaneously ignite
    based on temperature, pressure, and air-fuel ratio parameters.
    """)

    # Get fuel properties
    fuel_properties = generate_fuel_properties()

    # ========================================================================
    # SIDEBAR CONTROLS
    # ========================================================================
    st.sidebar.header("⚙️ Operating Parameters")

    # Fuel selector
    selected_fuel = st.sidebar.selectbox(
        "Select Fuel:",
        options=list(fuel_properties.keys()),
        index=0
    )

    fuel_props = fuel_properties[selected_fuel]

    st.sidebar.markdown("---")

    # Pressure slider (logarithmic feel)
    pressure = st.sidebar.slider(
        "Pressure (bar):",
        min_value=1.0,
        max_value=100.0,
        value=10.0,
        step=1.0,
        help="Higher pressure lowers the spontaneous ignition temperature"
    )

    # Temperature slider
    temperature = st.sidebar.slider(
        "Operating Temperature (°C):",
        min_value=50,
        max_value=800,
        value=400,
        step=10,
        help="Current operating temperature of the system"
    )

    # AFR ratio slider
    afr_ratio = st.sidebar.slider(
        "Air-Fuel Ratio (Relative to Stoichiometric):",
        min_value=0.5,
        max_value=2.0,
        value=1.0,
        step=0.05,
        help="1.0 = Stoichiometric, <1.0 = Rich, >1.0 = Lean"
    )

    st.sidebar.markdown("---")
    st.sidebar.info(f"""
    **Fuel Properties:**
    - Base SIT @ 1 bar: {fuel_props['SIT_base']}°C
    - Stoichiometric AFR: {fuel_props['stoich_afr']:.1f}
    - Current AFR: {afr_ratio:.2f} × stoichiometric
    """)

    # ========================================================================
    # SAFETY STATUS BANNER
    # ========================================================================
    is_safe = check_safety_status(temperature, pressure, fuel_props)
    sit_current = calculate_sit_pressure_effect(fuel_props, pressure)

    if is_safe:
        st.success(f"""
        ✅ **SAFE OPERATING CONDITIONS**
        
        Current Temperature: **{temperature}°C** | SIT at {pressure} bar: **{sit_current:.1f}°C**
        
        Temperature is {sit_current - temperature:.1f}°C below auto-ignition threshold.
        """)
    else:
        st.error(f"""
        ⚠️ **WARNING: AUTO-IGNITION ZONE**
        
        Current Temperature: **{temperature}°C** | SIT at {pressure} bar: **{sit_current:.1f}°C**
        
        Temperature is {temperature - sit_current:.1f}°C ABOVE auto-ignition threshold. IMMEDIATE ACTION REQUIRED!
        """)

    st.markdown("---")

    # ========================================================================
    # TAB INTERFACE
    # ========================================================================
    tab1, tab2 = st.tabs(
        ["📊 P-T Explosion Diagram", "📈 AFR Sensitivity Analysis"])

    # ========================================================================
    # TAB 1: P-T EXPLOSION DIAGRAM
    # ========================================================================
    with tab1:
        st.header("Pressure-Temperature Explosion Diagram")
        st.markdown(f"""
        This diagram shows the auto-ignition boundary for **{selected_fuel}**.
        - **Red Zone (Above Curve):** Auto-ignition will occur
        - **Green Zone (Below Curve):** Safe operating region
        - **Black Marker:** Your current operating point
        """)

        # Generate P-T diagram data
        pt_data = generate_pt_diagram_data(fuel_props, num_points=200)

        # Create figure
        fig = go.Figure()

        # Add safe zone (green fill below curve)
        fig.add_trace(go.Scatter(
            x=pt_data['Temperature_C'],
            y=pt_data['Pressure_bar'],
            fill='tonexty',
            fillcolor='rgba(46, 204, 113, 0.3)',
            line=dict(width=0),
            showlegend=True,
            name='Safe Zone',
            hoverinfo='skip'
        ))

        # Add danger zone (red fill above curve)
        # Create a closed polygon for the danger zone
        temp_extended = list(pt_data['Temperature_C']) + [pt_data['Temperature_C'].max(),
                                                          pt_data['Temperature_C'].min()]
        pressure_extended = list(pt_data['Pressure_bar']) + [100, 100]

        fig.add_trace(go.Scatter(
            x=temp_extended,
            y=pressure_extended,
            fill='toself',
            fillcolor='rgba(231, 76, 60, 0.3)',
            line=dict(width=0),
            showlegend=True,
            name='Auto-Ignition Zone',
            hoverinfo='skip'
        ))

        # Add boundary curve
        fig.add_trace(go.Scatter(
            x=pt_data['Temperature_C'],
            y=pt_data['Pressure_bar'],
            mode='lines',
            line=dict(color=fuel_props['color'], width=3),
            name=f'{selected_fuel} SIT Boundary',
            hovertemplate='<b>SIT Boundary</b><br>Temperature: %{x:.1f}°C<br>Pressure: %{y:.1f} bar<extra></extra>'
        ))

        # Add current operating point
        fig.add_trace(go.Scatter(
            x=[temperature],
            y=[pressure],
            mode='markers',
            marker=dict(
                size=15,
                color='black' if is_safe else 'red',
                symbol='circle',
                line=dict(color='white', width=2)
            ),
            name='Current Operating Point',
            hovertemplate='<b>Current Point</b><br>Temperature: %{x}°C<br>Pressure: %{y} bar<extra></extra>'
        ))

        # Update layout
        fig.update_layout(
            xaxis_title="Temperature (°C)",
            yaxis_title="Pressure (bar)",
            yaxis_type="log",
            hovermode='closest',
            height=600,
            showlegend=True,
            legend=dict(
                yanchor="top",
                y=0.99,
                xanchor="left",
                x=0.01
            ),
            plot_bgcolor='white',
            xaxis=dict(showgrid=True, gridcolor='lightgray'),
            yaxis=dict(showgrid=True, gridcolor='lightgray')
        )

        st.plotly_chart(fig, use_container_width=True)

        # Show data table
        with st.expander("📋 View Detailed P-T Data"):
            display_data = pt_data.copy()
            display_data['Pressure_bar'] = display_data['Pressure_bar'].round(
                2)
            display_data['Temperature_C'] = display_data['Temperature_C'].round(
                1)
            st.dataframe(display_data, use_container_width=True, height=300)

    # ========================================================================
    # TAB 2: AFR SENSITIVITY ANALYSIS
    # ========================================================================
    with tab2:
        st.header("Air-Fuel Ratio Sensitivity Analysis")
        st.markdown(f"""
        This chart shows how the Spontaneous Ignition Temperature varies with mixture composition
        at **{pressure} bar** for **{selected_fuel}**.
        
        The U-shaped curve demonstrates that:
        - Stoichiometric mixtures (~1.0) have the **lowest** SIT (easiest to ignite)
        - Rich (<1.0) and lean (>1.0) mixtures require **higher** temperatures to auto-ignite
        """)

        # Generate AFR sensitivity data
        afr_data = generate_afr_sensitivity_data(
            fuel_props, pressure, num_points=100)

        # Create figure
        fig2 = go.Figure()

        # Add sensitivity curve
        fig2.add_trace(go.Scatter(
            x=afr_data['AFR_Ratio'],
            y=afr_data['Temperature_C'],
            mode='lines',
            line=dict(color=fuel_props['color'], width=3),
            name=f'{selected_fuel} @ {pressure} bar',
            hovertemplate='<b>AFR Ratio: %{x:.2f}</b><br>SIT: %{y:.1f}°C<extra></extra>'
        ))

        # Add current AFR marker
        current_sit_afr = calculate_sit_afr_effect(fuel_props, afr_ratio)
        base_sit = calculate_sit_pressure_effect(fuel_props, pressure)
        current_sit_combined = base_sit * \
            (current_sit_afr / fuel_props['SIT_base'])

        fig2.add_trace(go.Scatter(
            x=[afr_ratio],
            y=[current_sit_combined],
            mode='markers',
            marker=dict(
                size=15,
                color='orange',
                symbol='diamond',
                line=dict(color='white', width=2)
            ),
            name='Current AFR',
            hovertemplate='<b>Current Setting</b><br>AFR Ratio: %{x:.2f}<br>SIT: %{y:.1f}°C<extra></extra>'
        ))

        # Add stoichiometric reference line
        fig2.add_vline(
            x=1.0,
            line_dash="dash",
            line_color="gray",
            annotation_text="Stoichiometric",
            annotation_position="top"
        )

        # Add rich/lean labels
        fig2.add_annotation(
            x=0.65,
            y=afr_data['Temperature_C'].max() * 0.95,
            text="RICH",
            showarrow=False,
            font=dict(size=14, color="gray")
        )

        fig2.add_annotation(
            x=1.75,
            y=afr_data['Temperature_C'].max() * 0.95,
            text="LEAN",
            showarrow=False,
            font=dict(size=14, color="gray")
        )

        # Update layout
        fig2.update_layout(
            xaxis_title="Air-Fuel Ratio (Relative to Stoichiometric)",
            yaxis_title="Spontaneous Ignition Temperature (°C)",
            hovermode='closest',
            height=600,
            showlegend=True,
            legend=dict(
                yanchor="top",
                y=0.99,
                xanchor="right",
                x=0.99
            ),
            plot_bgcolor='white',
            xaxis=dict(showgrid=True, gridcolor='lightgray'),
            yaxis=dict(showgrid=True, gridcolor='lightgray')
        )

        st.plotly_chart(fig2, use_container_width=True)

        # Key insights
        col1, col2, col3 = st.columns(3)

        with col1:
            min_sit = afr_data['Temperature_C'].min()
            min_afr = afr_data.loc[afr_data['Temperature_C'].idxmin(
            ), 'AFR_Ratio']
            st.metric(
                "Minimum SIT",
                f"{min_sit:.1f}°C",
                f"at AFR = {min_afr:.2f}"
            )

        with col2:
            st.metric(
                "Current SIT",
                f"{current_sit_combined:.1f}°C",
                f"{current_sit_combined - min_sit:.1f}°C above minimum"
            )

        with col3:
            mixture_type = "Stoichiometric" if 0.95 <= afr_ratio <= 1.05 else (
                "Rich" if afr_ratio < 1.0 else "Lean")
            st.metric(
                "Mixture Type",
                mixture_type,
                f"φ = {1/afr_ratio:.2f}"
            )

        # Show data table
        with st.expander("📋 View Detailed AFR Data"):
            display_data = afr_data.copy()
            display_data['AFR_Ratio'] = display_data['AFR_Ratio'].round(3)
            display_data['Temperature_C'] = display_data['Temperature_C'].round(
                1)
            st.dataframe(display_data, use_container_width=True, height=300)

    # ========================================================================
    # FOOTER
    # ========================================================================
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: gray; font-size: 0.9em;'>
    <b>SIT-Vis v1.0</b> | Process Safety Engineering Tool<br>
    ⚠️ This tool uses simplified empirical correlations for educational purposes. 
    Always consult official safety data sheets and conduct proper hazard analysis for real applications.
    </div>
    """, unsafe_allow_html=True)


# ============================================================================
# RUN APPLICATION
# ============================================================================
if __name__ == "__main__":
    main()
