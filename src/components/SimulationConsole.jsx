import React, { useState, useEffect } from 'react';
import { Play, Cpu, RefreshCw, Layers } from 'lucide-react';

export default function SimulationConsole({
  reforestation,
  setReforestation,
  cleanEnergy,
  setCleanEnergy,
  emissionsCap,
  setEmissionsCap,
  globalOffset,
  setGlobalOffset,
  onRunSimulation,
  isSimulating
}) {
  const [activeNodes, setActiveNodes] = useState([]);
  const [calculationStep, setCalculationStep] = useState('SYSTEM IDLE');
  const [progress, setProgress] = useState(0);

  // Animate the neural network nodes in idle state
  useEffect(() => {
    if (isSimulating) return;
    
    const interval = setInterval(() => {
      // Light up 2-3 random nodes
      const count = Math.floor(Math.random() * 3) + 1;
      const nodes = [];
      for (let i = 0; i < count; i++) {
        nodes.push(Math.floor(Math.random() * 5));
      }
      setActiveNodes(nodes);
    }, 1500);

    return () => clearInterval(interval);
  }, [isSimulating]);

  // Handle active simulation pipeline animation
  useEffect(() => {
    if (!isSimulating) {
      setProgress(0);
      setCalculationStep('SYSTEM IDLE');
      return;
    }

    const steps = [
      { p: 10, text: 'FEEDING INPUT VECTOR TO ENCODER...' },
      { p: 25, text: 'COMPUTING BACKWARD CANOPY COUPLING...' },
      { p: 45, text: 'RESOLVING FLUID DYNAMICS GRID...' },
      { p: 65, text: 'OPTIMIZING ECOLOGICAL WEIGHTS...' },
      { p: 85, text: 'EVALUATING SEA LEVEL RISE BOUNDS...' },
      { p: 100, text: 'DIVERGENCE COMPLETE. EXPORTING...' }
    ];

    let currentStep = 0;
    const interval = setInterval(() => {
      if (currentStep >= steps.length) {
        clearInterval(interval);
        return;
      }
      setProgress(steps[currentStep].p);
      setCalculationStep(steps[currentStep].text);
      
      // Light up nodes during simulation
      const nodes = Array.from({ length: 5 }, (_, idx) => idx);
      setActiveNodes(nodes);
      
      currentStep++;
    }, 400);

    return () => clearInterval(interval);
  }, [isSimulating]);

  return (
    <div className="glass-panel scanline relative flex flex-col justify-between h-full">
      <div>
        <div className="flex items-center gap-2 mb-4 border-b border-white/5 pb-2">
          <Cpu className="w-5 h-5 text-neon-blue animate-pulse" />
          <div>
            <h2 className="tech-header text-lg font-bold">Simulation Engine</h2>
            <p className="text-[10px] text-secondary font-tech">AI PREDICTIVE COUPLER</p>
          </div>
        </div>

        {/* POLICY SLIDERS */}
        <div className="space-y-4">
          <div className="slider-container">
            <div className="slider-label">
              <span>Reforestation Rate</span>
              <span className="font-tech text-neon-emerald">{reforestation}%</span>
            </div>
            <input 
              type="range" 
              min="0" 
              max="100" 
              value={reforestation} 
              onChange={(e) => setReforestation(parseInt(e.target.value))}
              disabled={isSimulating}
              className="slider-input" 
            />
            <p className="text-[9px] text-muted mt-1">Controls carbon absorption sink density and local canopy offset.</p>
          </div>

          <div className="slider-container">
            <div className="slider-label">
              <span>Clean Energy Grid Share</span>
              <span className="font-tech text-neon-blue">{cleanEnergy}%</span>
            </div>
            <input 
              type="range" 
              min="0" 
              max="100" 
              value={cleanEnergy} 
              onChange={(e) => setCleanEnergy(parseInt(e.target.value))}
              disabled={isSimulating}
              className="slider-input" 
            />
            <p className="text-[9px] text-muted mt-1">Replaces fossil fuel output, directly dropping thermal plume concentrations.</p>
          </div>

          <div className="slider-container">
            <div className="slider-label">
              <span>Industrial Emissions Cap</span>
              <span className="font-tech text-neon-crimson">{emissionsCap}%</span>
            </div>
            <input 
              type="range" 
              min="0" 
              max="100" 
              value={emissionsCap} 
              onChange={(e) => setEmissionsCap(parseInt(e.target.value))}
              disabled={isSimulating}
              className="slider-input" 
            />
            <p className="text-[9px] text-muted mt-1">Determines carbon emissions and particulate release levels in industrial zones.</p>
          </div>

          <div className="slider-container">
            <div className="slider-label">
              <span>Global Temperature Offset</span>
              <span className="font-tech text-neon-amber">
                {globalOffset >= 0 ? `+${globalOffset.toFixed(1)}` : globalOffset.toFixed(1)}°C
              </span>
            </div>
            <input 
              type="range" 
              min="-10" 
              max="40" 
              step="5"
              value={globalOffset * 10} 
              onChange={(e) => setGlobalOffset(parseFloat(e.target.value) / 10)}
              disabled={isSimulating}
              className="slider-input" 
            />
            <p className="text-[9px] text-muted mt-1">Models systemic macro-temperature background changes.</p>
          </div>
        </div>
      </div>

      {/* NEURAL NETWORK MONITOR */}
      <div className="mt-6 border-t border-white/5 pt-4">
        <h3 className="text-xs font-tech text-secondary mb-2 flex items-center gap-1.5">
          <Layers className="w-3.5 h-3.5 text-neon-blue" />
          NEURAL NETWORK LINK [FORECAST MODEL]
        </h3>
        
        {/* Animated Nodes and Links */}
        <div className="nn-display">
          <div className={`nn-node ${activeNodes.includes(0) ? 'active' : ''}`} title="Input layer" />
          <div className={`nn-link ${isSimulating ? 'active' : ''}`} />
          <div className={`nn-node ${activeNodes.includes(1) ? 'active' : ''}`} title="Hidden layer 1" />
          <div className={`nn-link ${isSimulating ? 'active' : ''}`} />
          <div className={`nn-node ${activeNodes.includes(2) ? 'active' : ''}`} title="Hidden layer 2" />
          <div className={`nn-link ${isSimulating ? 'active' : ''}`} />
          <div className={`nn-node ${activeNodes.includes(3) ? 'active' : ''}`} title="Hidden layer 3" />
          <div className={`nn-link ${isSimulating ? 'active' : ''}`} />
          <div className={`nn-node ${activeNodes.includes(4) ? 'active' : ''} output`} title="Prediction output layer" />
        </div>

        {/* Calculation console logging */}
        <div className="bg-black/60 border border-white/5 rounded-md p-2 font-mono text-[10px] mb-3 h-[42px] overflow-hidden flex flex-col justify-center">
          <div className="flex justify-between items-center text-secondary mb-0.5">
            <span className="truncate max-w-[80%]">{calculationStep}</span>
            <span className="text-neon-blue">{progress}%</span>
          </div>
          <div className="w-full bg-white/5 h-1 rounded-full overflow-hidden">
            <div 
              className="bg-gradient-to-r from-neon-blue to-neon-teal h-full transition-all duration-300"
              style={{ 
                width: `${progress}%`,
                background: 'linear-gradient(90deg, var(--neon-blue) 0%, var(--neon-teal) 100%)' 
              }} 
            />
          </div>
        </div>

        <button 
          onClick={onRunSimulation}
          disabled={isSimulating}
          className="btn btn-primary w-full"
        >
          {isSimulating ? (
            <>
              <RefreshCw className="w-4 h-4 animate-spin text-neon-blue" />
              Recalculating Twin Model...
            </>
          ) : (
            <>
              <Play className="w-4 h-4 text-neon-teal fill-current" />
              Predict Climate Trajectory
            </>
          )}
        </button>
      </div>
    </div>
  );
}
