import React from 'react';
import { Bell, Flame, Thermometer, Wind, AlertTriangle, CheckCircle, Info } from 'lucide-react';

export default function AnomalyFeed({ 
  alerts, 
  onSelectSector 
}) {
  
  // Icon selector based on alert type
  const getAlertIcon = (type) => {
    switch (type) {
      case 'thermal': return <Flame className="w-4 h-4 text-rose-500" />;
      case 'emissions': return <Wind className="w-4 h-4 text-purple-400" />;
      case 'temp_spike': return <Thermometer className="w-4 h-4 text-amber-500" />;
      case 'normal': return <CheckCircle className="w-4 h-4 text-emerald-400" />;
      default: return <AlertTriangle className="w-4 h-4 text-yellow-500" />;
    }
  };

  // Status style maps
  const getSeverityClass = (severity) => {
    switch (severity) {
      case 'critical': return 'critical';
      case 'warning': return 'warning';
      default: return 'nominal';
    }
  };

  return (
    <div className="glass-panel flex flex-col justify-between h-full" style={{ maxHeight: '350px' }}>
      <div>
        <div className="flex items-center justify-between mb-3 border-b border-white/5 pb-2">
          <div className="flex items-center gap-2">
            <Bell className="w-4 h-4 text-neon-crimson animate-pulse" />
            <div>
              <h2 className="tech-header text-xs font-bold">Anomaly Detector</h2>
              <p className="text-[9px] text-secondary font-tech">AI ECOLOGICAL ALERT STREAM</p>
            </div>
          </div>
          <span className="text-[9px] bg-red-500/10 border border-red-500/20 px-2 py-0.5 rounded text-red-400 font-tech animate-pulse">
            LIVE MONITORING
          </span>
        </div>

        {/* ALERTS FEED CONTAINER */}
        <div className="overflow-y-auto space-y-2 pr-1" style={{ maxHeight: '230px', minHeight: '180px' }}>
          {alerts.length > 0 ? (
            alerts.map((alert) => (
              <div 
                key={alert.id}
                onClick={() => onSelectSector(alert.sectorId)}
                className={`alert-item cursor-pointer flex items-start gap-2.5 ${getSeverityClass(alert.severity)}`}
              >
                <div className="mt-0.5 flex-shrink-0">
                  {getAlertIcon(alert.type)}
                </div>
                
                <div className="flex-1 min-w-0">
                  <div className="flex justify-between items-center mb-0.5">
                    <span className="text-[11px] font-semibold text-white truncate max-w-[70%]">
                      {alert.title}
                    </span>
                    <span className="text-[8px] font-tech text-muted">{alert.timestamp}</span>
                  </div>
                  <p className="text-[10px] text-secondary leading-tight truncate">
                    {alert.message}
                  </p>
                </div>
              </div>
            ))
          ) : (
            <div className="flex flex-col items-center justify-center py-10 text-center">
              <CheckCircle className="w-8 h-8 text-emerald-400 mb-2 opacity-50" />
              <p className="text-xs text-secondary font-tech">SYSTEM STABLE</p>
              <p className="text-[10px] text-muted">No climate anomalies detected in current cycle.</p>
            </div>
          )}
        </div>
      </div>

      <div className="mt-2 pt-2 border-t border-white/5 flex justify-between items-center text-[9px] text-muted font-tech">
        <span>SENSOR CONNECTIVITY: 100%</span>
        <span>SCAN INTERVAL: 5.0s</span>
      </div>
    </div>
  );
}
