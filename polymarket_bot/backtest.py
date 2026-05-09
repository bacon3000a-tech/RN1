"""
Moteur de backtest - Teste des stratégies sur des données historiques simulées
MODE 100% SIMULATION
"""

import random
from datetime import datetime, timedelta
from config import BACKTEST_DAYS, BACKTEST_TRADES_PER_DAY, STRATEGIES
from trade_simulator import TradeSimulator
from logger import log_info, log_section, generate_performance_report

class BacktestEngine:
    def __init__(self):
        """Initialise le moteur de backtest"""
        self.results = {}

    def generate_synthetic_trades(self, days=BACKTEST_DAYS, trades_per_day=BACKTEST_TRADES_PER_DAY):
        """Génère des trades synthétiques pour le backtest"""
        trades = []
        
        start_date = datetime.now() - timedelta(days=days)
        markets = ['BTC/USDC', 'ETH/USDC', 'AVAX/USDC', 'SOL/USDC', 'MATIC/USDC']
        
        for day_offset in range(days):
            current_date = start_date + timedelta(days=day_offset)
            daily_trades = random.randint(trades_per_day - 2, trades_per_day + 2)
            
            for _ in range(daily_trades):
                # Simuler une marche aléatoire des prix
                base_price = random.choice([60000, 2500, 30, 150, 0.8])
                price_change = random.uniform(-0.05, 0.05)
                entry_price = base_price * (1 + price_change)
                
                # Probabilité d'exit positive ou négative
                exit_direction = random.choice([-1, 1])
                exit_change = random.uniform(0, 0.08) * exit_direction
                exit_price = entry_price * (1 + exit_change)
                
                trade = {
                    'timestamp': current_date + timedelta(hours=random.randint(0, 23)),
                    'market': random.choice(markets),
                    'side': random.choice(['buy', 'sell']),
                    'amount': random.uniform(50, 500),
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'trader': f'0xtrader_{random.randint(1, 10):02d}',
                    'confidence': random.uniform(0.4, 0.95),
                }
                
                trades.append(trade)
        
        return sorted(trades, key=lambda x: x['timestamp'])

    def run_backtest(self, strategy_name='BALANCED', days=BACKTEST_DAYS):
        """
        Exécute un backtest avec une stratégie donnée
        
        Args:
            strategy_name: Nom de la stratégie (CONSERVATIVE, BALANCED, AGGRESSIVE)
            days: Nombre de jours à simuler
        """
        log_section(f"BACKTEST - {strategy_name} ({days} jours)")
        
        if strategy_name not in STRATEGIES:
            log_info(f"❌ Stratégie inconnue: {strategy_name}")
            return None
        
        strategy = STRATEGIES[strategy_name]
        simulator = TradeSimulator()
        trades = self.generate_synthetic_trades(days=days)
        
        log_info(f"📊 Trades générés: {len(trades)}")
        log_info(f"💡 Stratégie: {strategy_name}")
        log_info(f"   - Copy Threshold: {strategy['copy_threshold']:.0%}")
        log_info(f"   - Position Size: {strategy['position_size']:.1%}")
        log_info(f"   - Take Profit: {strategy['take_profit']:+.1%}")
        log_info(f"   - Stop Loss: {strategy['stop_loss']:+.1%}")
        
        processed = 0
        skipped = 0
        
        for trade in trades:
            # Vérifier le threshold de confiance
            if trade['confidence'] < strategy['copy_threshold']:
                skipped += 1
                continue
            
            # Vérifier le nombre max de positions
            open_pos = len(simulator.positions)
            if open_pos >= strategy['max_positions']:
                skipped += 1
                continue
            
            # Ouvrir une position
            pos = simulator.open_position(
                market=trade['market'],
                side=trade['side'],
                amount=trade['amount'] * strategy['position_size'],
                price=trade['entry_price'],
                trader=trade['trader'],
                confidence=trade['confidence']
            )
            
            if pos:
                processed += 1
                
                # Déterminer le prix de sortie en fonction du TP/SL
                if trade['side'] == 'buy':
                    tp_price = trade['entry_price'] * (1 + strategy['take_profit'])
                    sl_price = trade['entry_price'] * (1 + strategy['stop_loss'])
                else:
                    tp_price = trade['entry_price'] * (1 + strategy['stop_loss'])
                    sl_price = trade['entry_price'] * (1 + strategy['take_profit'])
                
                # Sélectionner entre le prix de sortie du trade ou TP/SL
                if trade['side'] == 'buy':
                    exit_price = max(min(trade['exit_price'], tp_price), sl_price)
                else:
                    exit_price = min(max(trade['exit_price'], tp_price), sl_price)
                
                # Fermer la position
                simulator.close_position(trade['market'], exit_price)
        
        # Résultats
        stats = simulator.get_portfolio_stats()
        
        log_info(f"\n📈 Résultats:")
        log_info(f"   Trades Traités: {processed}")
        log_info(f"   Trades Ignorés: {skipped}")
        
        result = {
            'strategy': strategy_name,
            'days': days,
            'trades_processed': processed,
            'trades_skipped': skipped,
            'stats': stats,
            'simulator': simulator,
        }
        
        self.results[strategy_name] = result
        
        generate_performance_report(stats)
        
        return result

    def compare_strategies(self, days=BACKTEST_DAYS):
        """Compare toutes les stratégies"""
        log_section(f"COMPARAISON DES STRATÉGIES ({days} jours)")
        
        comparison_results = {}
        
        for strategy_name in STRATEGIES.keys():
            result = self.run_backtest(strategy_name, days=days)
            if result:
                comparison_results[strategy_name] = result
        
        # Afficher le résumé
        log_section("RÉSUMÉ DE COMPARAISON")
        
        results_table = []
        for strategy_name, result in comparison_results.items():
            stats = result['stats']
            results_table.append({
                'Strategy': strategy_name,
                'Total Trades': stats['total_trades'],
                'Win Rate': f"{stats['win_rate']:.1%}",
                'PnL Total': f"${stats['total_pnl']:.2f}",
                'Return %': f"{stats['return_percent']:+.2%}",
                'Profit Factor': f"{stats['profit_factor']:.2f}x",
                'Max Drawdown': f"{stats['max_drawdown']:.1%}",
            })
        
        for row in results_table:
            log_info(f"{row['Strategy']:12} | {row['Total Trades']:3} | "
                    f"{row['Win Rate']:>6} | {row['PnL Total']:>10} | "
                    f"{row['Return %']:>7} | {row['Profit Factor']:>6}x | "
                    f"{row['Max Drawdown']:>7}")
        
        # Trouver la meilleure stratégie
        best_strategy = max(
            comparison_results.items(),
            key=lambda x: x[1]['stats']['total_pnl']
        )
        
        log_info(f"\n🏆 Meilleure stratégie: {best_strategy[0]} "
                f"(PnL: ${best_strategy[1]['stats']['total_pnl']:.2f})")
        
        return comparison_results

    def export_backtest_results(self, filename='backtest_results.json'):
        """Exporte les résultats du backtest en JSON"""
        import json
        
        data = {
            'timestamp': datetime.now().isoformat(),
            'results': {}
        }
        
        for strategy_name, result in self.results.items():
            data['results'][strategy_name] = {
                'stats': result['stats'],
                'trades_processed': result['trades_processed'],
                'trades_skipped': result['trades_skipped'],
            }
        
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        log_info(f"✅ Résultats du backtest exportés vers {filename}")
        return filename

if __name__ == "__main__":
    engine = BacktestEngine()
    
    print("\n🧪 Test du moteur de backtest")
    print("=" * 50)
    
    # Lancer un backtest
    result = engine.run_backtest('BALANCED', days=7)
    
    # Comparer les stratégies
    print("\n" + "=" * 50)
    comparison = engine.compare_strategies(days=7)
