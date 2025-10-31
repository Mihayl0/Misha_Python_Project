# Import packages
from dash import Dash, html, dash_table, dcc, Input, Output
import pandas as pd
import numpy as np
import plotly.express as px 
from load_data import *

dataframes = load_data()
df_medals = dataframes["medals_total.csv"]

# --- New: locate and normalize a swimming/results dataframe (needed by the dashboard) ---
swim_df = None
swim_name = None
events = []

for fname, df in dataframes.items():
    if 'swim' in fname.lower() or 'swimming' in fname.lower():
        swim_df = df.copy()
        swim_name = fname
        break

# DEBUG: print what we found for swim data (inspect terminal after starting app)
if swim_df is None:
    print("DEBUG: No swim dataframe detected among:", list(dataframes.keys()))
else:
    print("DEBUG: swim dataframe detected:", swim_name)
    print("DEBUG: swim columns:", list(swim_df.columns[:50]))
    print("DEBUG: swim sample rows:\n", swim_df.head(3).to_string(index=False))

event_col = gender_col = time_col = rank_col = None
country_col = None

if swim_df is not None:
    cols_lower = {c.lower(): c for c in swim_df.columns}

    def pick_col(candidates):
        for cand in candidates:
            if cand.lower() in cols_lower:
                return cols_lower[cand.lower()]
        return None

    event_col = pick_col(['event_name', 'event_name', 'Discipline', 'discipline', 'Event Name', 'race'])
    gender_col = pick_col(['Gender', 'gender', 'Sex', 'sex'])
    time_col = pick_col(['Time', 'time', 'Result', 'result', 'FinishTime', 'finish_time', 'Time (s)'])
    rank_col = pick_col(['Rank', 'rank', 'Place', 'place', 'Position', 'position', 'Pos'])
    # Detect a country column (common variants)
    country_col = pick_col(['Country', 'country', 'Nation', 'nation', 'NOC', 'Team', 'team'])

    import re
    def parse_time_to_seconds(val):
        if pd.isna(val):
            return np.nan
        if isinstance(val, (int, float, np.number)):
            return float(val)
        s = str(val).strip()
        if s == '':
            return np.nan
        try:
            # H:MM:SS.ss or M:SS.ss
            if ':' in s:
                parts = [p for p in s.split(':') if p != '']
                seconds = float(parts[-1])
                if len(parts) >= 2:
                    seconds += int(parts[-2]) * 60
                if len(parts) == 3:
                    seconds += int(parts[-3]) * 3600
                return seconds
            # otherwise remove non-digits except dot and convert
            cleaned = re.sub(r'[^0-9.]', '', s)
            if cleaned == '':
                return np.nan
            return float(cleaned)
        except Exception:
            return np.nan

    # standardize numeric/time columns
    if time_col is not None:
        swim_df['time_sec'] = swim_df[time_col].apply(parse_time_to_seconds)
    else:
        swim_df['time_sec'] = np.nan

    if rank_col is not None:
        swim_df['rank_num'] = pd.to_numeric(swim_df[rank_col], errors='coerce')
    else:
        swim_df['rank_num'] = np.nan

    # create canonical string columns for event, gender, country so callbacks use stable names
    if event_col is not None:
        swim_df['event_name'] = swim_df[event_col].astype(str).str.strip().replace({'': np.nan})
        events = sorted([e for e in swim_df['event_name'].dropna().unique()])
    else:
        swim_df['event_name'] = np.nan
        events = []

    if gender_col is not None:
        swim_df['gender'] = swim_df[gender_col].astype(str).str.strip().replace({'': np.nan})
    else:
        swim_df['gender'] = np.nan

    if country_col is not None:
        swim_df['country'] = swim_df[country_col].astype(str).str.strip().replace({'': np.nan})
    else:
        swim_df['country'] = np.nan
# --- end swim detection/normalization ---

# Get top 10 countries by total medals for first chart
top10_total = df_medals.nlargest(10, 'Total')

# Get top 20 countries by gold medals for second chart
top20_gold = df_medals.nlargest(20, 'Gold Medal')

# Melt the dataframe to get it in the right format for stacked bar chart
medal_cols = ['Gold Medal', 'Silver Medal', 'Bronze Medal']
df_melted = pd.melt(
    top10_total,
    id_vars=['country'],
    value_vars=medal_cols,
    var_name='Medal',
    value_name='Number of Medals'
)

# Clean up medal names (remove " Medal" suffix)
df_melted['Medal'] = df_melted['Medal'].str.replace(' Medal', '')

app = Dash()

app.layout = html.Div([
    html.H1('Olympics Data Dashboard'),

    # --- New: Swimming results controls + box plot (moved to top) ---
    html.Div([
        html.H2("Swimming results by event"),
        dcc.RadioItems(
            id='gender-toggle',
            options=[
                {'label': 'Male', 'value': 'Male'},
                {'label': 'Female', 'value': 'Female'}
            ],
            value='Male',
            inline=True
        ),
        dcc.Dropdown(
            id='event-dropdown',
            options=[{'label': ev, 'value': ev} for ev in events],
            # set a safe default to render the first plot immediately when we have events
            value=(events[0] if len(events) > 0 else None),
            placeholder='Select event (e.g. 100m Backstroke)'
        ),
        dcc.RadioItems(
            id='metric-toggle',
            options=[
                {'label': 'Time (seconds)', 'value': 'time'},
                {'label': 'Rank distribution', 'value': 'rank'}
            ],
            value='time',
            inline=True
        ),
        dcc.Graph(id='swim-box', config={'displayModeBar': True})
    ], style={'marginTop': '16px', 'marginBottom': '32px'}),

    # First chart: Stacked medal chart
    dcc.Graph(figure=
        px.bar(
            df_melted,
            x='country',
            y='Number of Medals',
            color='Medal',
            title='Top 10 Countries by Total Medals',
            barmode='stack',
            color_discrete_map={
                'Gold': '#FFD700',
                'Silver': '#C0C0C0',
                'Bronze': '#CD7F32'
            },
            category_orders={"Medal": ["Bronze", "Silver", "Gold"]}
        )
    ),
    # Second chart: Gold medals chart
    dcc.Graph(figure=
        px.bar(
            top20_gold,
            x='country',
            y='Gold Medal',
            title='Top 20 Countries by Gold Medals',
            color_discrete_sequence=["#3F7CE6"]  # Gold color
        )
    ),

    *[
        html.Div([
            html.H2(filename),
            dash_table.DataTable(
                data=df.to_dict('records'),
                page_size=10,
                style_table={'overflowX': 'auto'}
            )
        ])
        for filename, df in dataframes.items()
    ]
])

# --- Callback to update swimming box plot ---
@app.callback(
    [
        Output('event-dropdown', 'options'),
        Output('swim-box', 'figure')
    ],
    [
        Input('event-dropdown', 'value'),
        Input('metric-toggle', 'value'),
        Input('gender-toggle', 'value')
    ]
)
def update_swim_plot(selected_event, metric, gender_choice):
    try:
        # If no swim dataframe available, return placeholder
        if swim_df is None:
            return [], px.scatter(title='No swimming data found in loaded files')

        df = swim_df.copy()
        

        # Build dropdown options from canonical 'event_name' column
        opts = []
        if 'event_name' in swim_df.columns:
            evs = [str(e).strip() for e in swim_df['event_name'].dropna().unique() if str(e).strip() != '']
            evs = sorted(evs)
            opts = [{'label': ev, 'value': ev} for ev in evs]
            print(opts)

        # If the current selected_event isn't in the available options, ignore it
        if selected_event not in [o['value'] for o in opts]:
            selected_event = None

        # Filter by event using canonical column
        if selected_event:
            df = df[df['event_name'] == selected_event]

        # Filter gender using canonical column
        if 'gender' in df.columns and gender_choice:
            gender_vals = df['gender'].astype(str).str.strip().str.lower()
            if gender_choice.lower() in gender_vals.unique():
                df = df[gender_vals == gender_choice.lower()]
            else:
                first = gender_choice[0].lower()
                df = df[gender_vals.str.startswith(first)]

        # LIMIT: keep only top 15 people per event (or top 15 for selected event)
        limit_n = 15
        has_rank = 'rank_num' in df.columns and df['rank_num'].notna().any()
        has_time = 'time_sec' in df.columns and df['time_sec'].notna().any()

        if selected_event:
            # For a single event, take top 15 by rank if available, else by time, else first 15
            if has_rank:
                df = df.sort_values('rank_num', na_position='last').head(limit_n)
            elif has_time:
                df = df.sort_values('time_sec', na_position='last').head(limit_n)
            else:
                df = df.head(limit_n)
        else:
            # No specific event selected: limit to top 15 per event group if possible
            if 'event_name' in df.columns:
                if has_rank:
                    df = df.sort_values(['event_name', 'rank_num'], na_position='last').head(limit_n)
                elif has_time:
                    df = df.sort_values(['event_name', 'time_sec'], na_position='last').head(limit_n)
                else:
                    df = df.head(limit_n)
            else:
                df = df.head(limit_n)

        
        # Choose y-axis
        if metric == 'time':
            if not has_time:
                return opts, px.scatter(title='No time data available for selected filters')
            y_col = 'time_sec'
            y_label = 'Time (s)'
        else:
            if not has_rank:
                return opts, px.scatter(title='No rank data available for selected filters')
            y_col = 'rank_num'
            y_label = 'Rank'

        # Choose x-axis: show country boxes when country column exists and not too many categories
        x_axis = None
        if 'participant_country' in df.columns and df['participant_country'].notna().any():
            n_countries = df['participant_country'].nunique()
            if n_countries <= 20:
                x_axis = 'participant_country'

        title = f"{selected_event or 'All events'} — {gender_choice} — {('Time' if metric=='time' else 'Rank')}"
        # build safe labels (avoid None as a key)
        labels = {y_col: y_label}
        if x_axis:
            labels[x_axis] = 'participant_country'
            fig = px.box(
                df,
                x=x_axis,
                y=y_col,
                title=title,
                labels=labels
            )
        else:
            fig = px.box(
                df,
                y=y_col,
                title=title,
                labels=labels
            )
            fig.update_layout(xaxis={'visible': False})
        print("RETURN HERE")
        return opts, fig

    except Exception as e:
        # Print traceback to terminal for debugging and return a placeholder figure
        import traceback
        print("ERROR in update_swim_plot:", e)
        traceback.print_exc()
        print(swim_df["event_name"].unique())
        return swim_df["event_name"].unique(), px.scatter(title=f"Error generating swim plot: {e}")
# --- end callback ---

if __name__ == '__main__':
    app.run(debug=True)
