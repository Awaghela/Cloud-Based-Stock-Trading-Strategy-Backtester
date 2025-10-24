import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import yfinance as yf
from flask import Flask, render_template, request, flash
import psycopg2
import io
import base64
import os

# Initialize the Flask app
app = Flask(__name__)
app.secret_key = 'supersecretkey'  # Required for flash messages

# PostgreSQL connection parameters
POSTGRES_USER = os.getenv('POSTGRES_USER', 'stock_user')
POSTGRES_PASSWORD = os.getenv('POSTGRES_PASSWORD', 'Aayushi17')
POSTGRES_HOST = os.getenv('POSTGRES_HOST', '127.0.0.1')
POSTGRES_PORT = os.getenv('POSTGRES_PORT', '5432')
POSTGRES_DB = os.getenv('POSTGRES_DB', 'stock_data')

# Function to get PostgreSQL connection
def get_db_connection():
    return psycopg2.connect(
        dbname=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        host=POSTGRES_HOST,
        port=POSTGRES_PORT
    )

@app.route('/', methods=['GET', 'POST'])
def index():
    plot_url = None
    metrics = None
    # Default values for form fields
    ticker = ""
    start_date = ""
    end_date = ""
    strategy = "MACD"

    if request.method == 'POST':
        try:
            # Get form data
            ticker = request.form['ticker']
            start_date = request.form['start_date']
            end_date = request.form['end_date']
            strategy = request.form['strategy']

            # Connect to the database
            conn = get_db_connection()
            cursor = conn.cursor()

            # Fetch data from the database
            query = """
                SELECT date, open, high, low, close, adj_close, volume, ticker
                FROM historical_data
                WHERE ticker = %s AND date BETWEEN %s AND %s
            """
            data = pd.read_sql_query(query, conn, params=(ticker, start_date, end_date))

            if data.empty:
                # Fetch historical data from yFinance
                data = yf.download(ticker, start=start_date, end=end_date)
                if data.empty:
                    flash('No data found for the given ticker and date range. Please try again.', 'danger')
                    return render_template('index.html', plot_url=plot_url, metrics=metrics, ticker=ticker, start_date=start_date, end_date=end_date, strategy=strategy)

                # Flatten MultiIndex if it exists
                if isinstance(data.columns, pd.MultiIndex):
                    data.columns = [col[0] if isinstance(col, tuple) else col for col in data.columns]

                # Rename and format columns
                data.reset_index(inplace=True)
                data = data.rename(columns={
                    'Date': 'date',
                    'Adj Close': 'adj_close',
                    'Close': 'close',
                    'High': 'high',
                    'Low': 'low',
                    'Open': 'open',
                    'Volume': 'volume'
                })

                data['ticker'] = ticker
                data = data[['date', 'ticker', 'open', 'high', 'low', 'close', 'adj_close', 'volume']]

                # Insert data into the database
                insert_query = """
                    INSERT INTO historical_data (date, ticker, open, high, low, close, adj_close, volume)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """
                for row in data.itertuples(index=False):
                    cursor.execute(insert_query, (row.date, row.ticker, row.open, row.high, row.low, row.close, row.adj_close, row.volume))
                conn.commit()

            # Calculate daily returns
            data['Daily_Return'] = data['close'].pct_change()

            if strategy == 'MACD':
                # MACD Strategy
                data['EMA_12'] = data['close'].ewm(span=12, adjust=False).mean()
                data['EMA_26'] = data['close'].ewm(span=26, adjust=False).mean()
                data['MACD'] = data['EMA_12'] - data['EMA_26']
                data['Signal_Line'] = data['MACD'].ewm(span=9, adjust=False).mean()
                data['Signal'] = 0
                data.loc[data['MACD'] > data['Signal_Line'], 'Signal'] = 1
                data.loc[data['MACD'] <= data['Signal_Line'], 'Signal'] = -1

            elif strategy == 'Moving Average Crossover':
                # Moving Average Crossover Strategy
                data['Short_MA'] = data['close'].rolling(window=20).mean()
                data['Long_MA'] = data['close'].rolling(window=50).mean()
                data['Signal'] = 0
                data.loc[data['Short_MA'] > data['Long_MA'], 'Signal'] = 1
                data.loc[data['Short_MA'] <= data['Long_MA'], 'Signal'] = -1

            elif strategy == 'RSI':
                # RSI Strategy
                delta = data['close'].diff()
                gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
                rs = gain / loss
                data['RSI'] = 100 - (100 / (1 + rs))
                data['Signal'] = 0
                data.loc[data['RSI'] < 30, 'Signal'] = 1
                data.loc[data['RSI'] > 70, 'Signal'] = -1

            elif strategy == 'Bollinger Bands':
                # Bollinger Bands Strategy
                data['20_MA'] = data['close'].rolling(window=20).mean()
                data['Upper_Band'] = data['20_MA'] + 2 * data['close'].rolling(window=20).std()
                data['Lower_Band'] = data['20_MA'] - 2 * data['close'].rolling(window=20).std()
                data['Signal'] = 0
                data.loc[data['close'] < data['Lower_Band'], 'Signal'] = 1
                data.loc[data['close'] > data['Upper_Band'], 'Signal'] = -1

            elif strategy == 'Momentum':
                # Momentum Strategy
                data['Momentum'] = data['close'] - data['close'].shift(10)
                data['Signal'] = 0
                data.loc[data['Momentum'] > 0, 'Signal'] = 1
                data.loc[data['Momentum'] <= 0, 'Signal'] = -1

            # Calculate strategy returns
            data['Strategy_Return'] = data['Signal'].shift(1) * data['Daily_Return']
            data['Cumulative_Market_Return'] = (1 + data['Daily_Return']).cumprod()
            data['Cumulative_Strategy_Return'] = (1 + data['Strategy_Return']).cumprod()

            # Calculate metrics
            initial_capital = 10000
            final_value = initial_capital * data['Cumulative_Strategy_Return'].iloc[-1]
            net_profit_loss = final_value - initial_capital
            roi = (net_profit_loss / initial_capital) * 100
            risk_free_rate = 0.01
            excess_return = data['Strategy_Return'] - (risk_free_rate / 252)
            sharpe_ratio = excess_return.mean() / excess_return.std() * np.sqrt(252)
            cumulative_max = data['Cumulative_Strategy_Return'].cummax()
            drawdown = (data['Cumulative_Strategy_Return'] - cumulative_max) / cumulative_max
            max_drawdown = drawdown.min()

            # Plot the results
            plt.figure(figsize=(12, 6))
            plt.plot(data['date'], data['Cumulative_Market_Return'], label='Market Return', linestyle='-', linewidth=2, color='blue')
            plt.plot(data['date'], data['Cumulative_Strategy_Return'], label='Strategy Return', linestyle='--', linewidth=2, color='green')
            plt.scatter(data['date'][data['Signal'] == 1], data['Cumulative_Strategy_Return'][data['Signal'] == 1], 
                        label='Buy Signal', color='lime', marker='^', alpha=0.8)
            plt.scatter(data['date'][data['Signal'] == -1], data['Cumulative_Strategy_Return'][data['Signal'] == -1], 
                        label='Sell Signal', color='red', marker='v', alpha=0.8)
            plt.title(f'Cumulative Returns for {ticker} ({strategy})', fontsize=16)
            plt.xlabel('Date', fontsize=12)
            plt.ylabel('Cumulative Returns', fontsize=12)
            plt.legend(loc='upper left', fontsize=12)
            plt.grid(True, linestyle='--', alpha=0.6)

            # Save the plot to a string buffer
            buf = io.BytesIO()
            plt.savefig(buf, format='png')
            buf.seek(0)
            plot_url = base64.b64encode(buf.getvalue()).decode('utf8')
            plt.close()

            # Prepare metrics
            metrics = {
                'Net Profit/Loss': f'${net_profit_loss:.2f}',
                'Return on Investment (ROI)': f'{roi:.2f}%',
                'Sharpe Ratio': f'{sharpe_ratio:.2f}',
                'Maximum Drawdown': f'{max_drawdown:.2%}'
            }

        except Exception as e:
            flash(f'An error occurred: {str(e)}', 'danger')

        finally:
            cursor.close()
            conn.close()

    return render_template(
        'index.html', 
        plot_url=plot_url, 
        metrics=metrics, 
        ticker=ticker, 
        start_date=start_date, 
        end_date=end_date, 
        strategy=strategy
    )

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
