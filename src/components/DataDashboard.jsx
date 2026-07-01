import React from 'react';
import { 
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  BarChart, Bar, Cell
} from 'recharts';
import { BarChart3, Activity, Info } from 'lucide-react';

export default function DataDashboard({ 
  historicalData, 
  selectedSector, 
  basinAverages 
}) {
  
  // Format bar data for selected sector vs basin averages
  const getComparisonData = () => {
    if (!selectedSector) return [];
    
    return [
      {
        name: 'Temp (°C)',
        Sector: parseFloat(selectedSector.metrics.temp.toFixed(1)),
        BasinAvg: parseFloat(basinAverages.temp.toFixed(1)),
        unit: '°C'
      },
      {
        name: 'Rain (mm)',
        Sector: parseFloat(selectedSector.metrics.rainfall.toFixed(1)),
        BasinAvg: parseFloat(basinAverages.rainfall.toFixed(1)),
        unit: 'mm'
      },
      {
        name: 'Carbon (ppm/10)', // scaled down for visual balance
        Sector: Math.round(selectedSector.metrics.carbon / 10),
        BasinAvg: Math.round(basinAverages.carbon / 10),
        unit: 'ppm'
      },
      {
        name: 'Canopy (%)',
        Sector: Math.round(selectedSector.metrics.vegetation),
        BasinAvg: Math.round(basinAverages.vegetation),
        unit: '%'
      }
    ];
  };

  const barData = getComparisonData();

  // Custom tooltips to present clean, readable metric tables
  const CustomTooltipLine = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-slate-950/95 border border-cyan-500/30 p-3 rounded-lg text-xs font-sans shadow-2xl">
          <p className="font-tech text-neon-blue mb-1.5 font-bold">YEAR: {label}</p>
          <div className="space-y-1">
            {payload.map((item) => (
              <div key={item.name} className="flex justify-between gap-4">
                <span style={{ color: item.color }} className="capitalize">{item.name}:</span>
                <span className="font-tech font-bold text-white">
                  {item.value.toFixed(1)}
                  {item.name.includes('Temp') ? '°C' : item.name.includes('CO₂') ? ' ppm' : ' mm/d'}
                </span>
              </div>
            ))}
          </div>
        </div>
      );
    }
    return null;
  };

  const CustomTooltipBar = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      const unit = payload[0].payload.unit;
      return (
        <div className="bg-slate-950/95 border border-cyan-500/30 p-3 rounded-lg text-xs font-sans shadow-2xl">
          <p className="font-tech text-white mb-1.5 font-bold uppercase">{label}</p>
          <div className="space-y-1">
            {payload.map((item) => (
              <div key={item.name} className="flex justify-between gap-4">
                <span style={{ color: item.color }} className="font-semibold">{item.name}:</span>
                <span className="font-tech font-bold text-white">
                  {label.includes('Carbon') ? item.value * 10 : item.value}
                  {unit}
                </span>
              </div>
            ))}
          </div>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 h-full">
      {/* 2050 PROGNOSIS CHART */}
      <div className="glass-panel relative flex flex-col justify-between" style={{ minHeight: '320px' }}>
        <div className="flex items-center gap-2 mb-3">
          <Activity className="w-5 h-5 text-neon-blue" />
          <div>
            <h2 className="tech-header text-sm font-bold">Ecological Forecast 2050</h2>
            <p className="text-[10px] text-secondary font-tech">SYSTEM INTEGRATED FORECAST CHART</p>
          </div>
        </div>

        <div className="flex-1 w-full mt-2" style={{ minHeight: '220px' }}>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart
              data={historicalData}
              margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
            >
              <defs>
                <linearGradient id="colorTemp" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="var(--neon-crimson)" stopOpacity={0.8}/>
                  <stop offset="95%" stopColor="var(--neon-crimson)" stopOpacity={0.1}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="year" stroke="var(--text-muted)" fontSize={10} tickLine={false} />
              <YAxis stroke="var(--text-muted)" fontSize={10} tickLine={false} />
              <Tooltip content={<CustomTooltipLine />} />
              <Legend iconSize={8} iconType="circle" wrapperStyle={{ fontSize: 10, paddingTop: 10 }} />
              <Line 
                type="monotone" 
                dataKey="temp" 
                stroke="var(--neon-crimson)" 
                strokeWidth={2}
                dot={{ r: 3, fill: 'var(--neon-crimson)', strokeWidth: 0 }}
                activeDot={{ r: 5 }}
                name="Temperature"
              />
              <Line 
                type="monotone" 
                dataKey="carbon" 
                stroke="var(--neon-purple)" 
                strokeWidth={2}
                dot={{ r: 3, fill: 'var(--neon-purple)', strokeWidth: 0 }}
                activeDot={{ r: 5 }}
                name="CO₂ Carbon Index"
              />
              <Line 
                type="monotone" 
                dataKey="rainfall" 
                stroke="var(--neon-blue)" 
                strokeWidth={2}
                dot={{ r: 3, fill: 'var(--neon-blue)', strokeWidth: 0 }}
                activeDot={{ r: 5 }}
                name="Monsoon Rainfall"
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* COMPARATIVE BAR CHART */}
      <div className="glass-panel relative flex flex-col justify-between" style={{ minHeight: '320px' }}>
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-neon-teal" />
            <div>
              <h2 className="tech-header text-sm font-bold">
                {selectedSector ? `${selectedSector.name} vs. Basin` : 'Sector Comparison'}
              </h2>
              <p className="text-[10px] text-secondary font-tech">LOCALIZED SENSOR DIFFERENTIALS</p>
            </div>
          </div>
          
          {selectedSector && (
            <span className="text-[10px] bg-cyan-500/10 border border-cyan-500/25 px-2 py-0.5 rounded text-neon-blue font-tech">
              SEC-0{selectedSector.id} ACTIVE
            </span>
          )}
        </div>

        {selectedSector ? (
          <div className="flex-1 w-full mt-2" style={{ minHeight: '220px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={barData}
                margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="name" stroke="var(--text-muted)" fontSize={10} tickLine={false} />
                <YAxis stroke="var(--text-muted)" fontSize={10} tickLine={false} />
                <Tooltip content={<CustomTooltipBar />} />
                <Legend iconSize={8} iconType="rect" wrapperStyle={{ fontSize: 10, paddingTop: 10 }} />
                <Bar dataKey="Sector" fill="var(--neon-blue)" radius={[4, 4, 0, 0]} name="Active Sector" />
                <Bar dataKey="BasinAvg" fill="rgba(255, 255, 255, 0.15)" radius={[4, 4, 0, 0]} name="Basin Average" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="flex-grow flex flex-col items-center justify-center text-center p-6 border border-dashed border-white/5 rounded-lg my-2">
            <Info className="w-8 h-8 text-muted mb-2 animate-bounce" />
            <p className="text-xs text-secondary font-tech mb-1">NO SECTOR LINKED</p>
            <p className="text-[11px] text-muted max-w-[200px]">
              Click on any sector in the climate grid map to overlay localized sensor comparative dashboards.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
