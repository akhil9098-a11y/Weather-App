import React, { useState, useMemo, useEffect } from 'react';
import { 
  ShieldAlert, Settings, Thermometer, Wind, Sprout, 
  Activity, HelpCircle, Layers, Info, Gauge, Eye, Database, Upload, CheckCircle2, AlertCircle
} from 'lucide-react';
import DigitalTwinMap from './components/DigitalTwinMap';
import SimulationConsole from './components/SimulationConsole';
import DataDashboard from './components/DataDashboard';
import AnomalyFeed from './components/AnomalyFeed';
import AIAdvisor from './components/AIAdvisor';

// Base sectors representing the Mumbai-Pune & Arabian Sea Grid (Lat: 18.0N - 19.5N, Lon: 72.5E - 74.0E)
const BASE_SECTORS = [
  { id: 1, name: 'North Konkan Coast', type: 'land', baseTemp: 26.8, baseRain: 14.5, baseCarbon: 410, baseVeg: 40, canopyInfluence: 0.2, indInfluence: 0.15 },
  { id: 2, name: 'Mumbai Metropolitan Area', type: 'land', baseTemp: 31.4, baseRain: 18.2, baseCarbon: 560, baseVeg: 12, canopyInfluence: 0.4, indInfluence: 0.95 },
  { id: 3, name: 'Coastal Arabian Sea', type: 'sea', baseTemp: 28.2, baseRain: 12.0, baseCarbon: 390, baseVeg: 0, canopyInfluence: 0.05, indInfluence: 0.1 },
  { id: 4, name: 'Thane Industrial Corridor', type: 'land', baseTemp: 32.5, baseRain: 16.8, baseCarbon: 580, baseVeg: 8, canopyInfluence: 0.3, indInfluence: 0.9 },
  { id: 5, name: 'Western Ghats Canopy', type: 'land', baseTemp: 23.5, baseRain: 28.5, baseCarbon: 370, baseVeg: 90, canopyInfluence: 0.9, indInfluence: 0.02 },
  { id: 6, name: 'Bhira Catchment Zone', type: 'land', baseTemp: 24.2, baseRain: 32.0, baseCarbon: 380, baseVeg: 78, canopyInfluence: 0.7, indInfluence: 0.05 },
  { id: 7, name: 'Pune Municipal Grid', type: 'land', baseTemp: 29.8, baseRain: 9.8, baseCarbon: 480, baseVeg: 18, canopyInfluence: 0.3, indInfluence: 0.6 },
  { id: 8, name: 'Arabian Sea Deep Water', type: 'sea', baseTemp: 26.4, baseRain: 10.5, baseCarbon: 375, baseVeg: 0, canopyInfluence: 0.02, indInfluence: 0.05 },
  { id: 9, name: 'Shirur Agricultural Zone', type: 'land', baseTemp: 30.5, baseRain: 7.2, baseCarbon: 410, baseVeg: 55, canopyInfluence: 0.5, indInfluence: 0.2 }
];

export default function App() {
  // Input parameters (live slider positions)
  const [reforestation, setReforestation] = useState(25);
  const [cleanEnergy, setCleanEnergy] = useState(30);
  const [emissionsCap, setEmissionsCap] = useState(80);
  const [globalOffset, setGlobalOffset] = useState(1.5);

  // Staged params actually active in the simulation calculations
  const [appliedParams, setAppliedParams] = useState({
    reforestation: 25,
    cleanEnergy: 30,
    emissionsCap: 80,
    globalOffset: 1.5
  });

  const [isSimulating, setIsSimulating] = useState(false);
  const [selectedSectorId, setSelectedSectorId] = useState(2); // Default to Mumbai Area
  const [activeOverlay, setActiveOverlay] = useState('aqi');
  const [alerts, setAlerts] = useState([]);

  // Data Integration Panel state
  const [dataSourceMode, setDataSourceMode] = useState('simulated'); // 'simulated' or 'real_obs'
  const [isParsingFile, setIsParsingFile] = useState(false);
  const [uploadLog, setUploadLog] = useState('');
  const [activeFileDetails, setActiveFileDetails] = useState(null);

  // Real-world uploaded observation matrix seed
  const [realObservations, setRealObservations] = useState(null);

  // Calculate sector metrics dynamically
  const sectors = useMemo(() => {
    const { reforestation, cleanEnergy, emissionsCap, globalOffset } = appliedParams;

    return BASE_SECTORS.map((sec) => {
      // If real observations are loaded, we use them as our baseline data
      const realData = realObservations ? realObservations[sec.id - 1] : null;
      
      const baselineTemp = realData ? realData.temp : sec.baseTemp;
      const baselineRain = realData ? realData.rainfall : sec.baseRain;
      const baselineCarbon = realData ? realData.carbon : sec.baseCarbon;
      const baselineVeg = realData ? realData.vegetation : sec.baseVeg;

      let temp;
      if (sec.type === 'sea') {
        // Sea Surface Temperature (SST): lower fluctuations, affected by global offset
        temp = baselineTemp + globalOffset * 0.8 + (emissionsCap / 100) * 1.5 - (cleanEnergy / 100) * 0.5;
      } else {
        // Land Surface Temperature (LST): responds strongly to canopy density, emissions, and urban factors
        const heatIslandEffect = (emissionsCap / 100) * 6.5 * sec.indInfluence;
        const forestCooling = (reforestation / 100) * 4.0 * sec.canopyInfluence;
        const energyTransition = (cleanEnergy / 100) * 1.8 * sec.indInfluence;
        temp = baselineTemp + globalOffset + heatIslandEffect - forestCooling - energyTransition;
      }

      // Rainfall (in mm): IMD gridded rainfall calculations
      // Reforestation helps retain and slightly increase precipitation in catchment zones
      const rainOffset = (reforestation / 100) * 6.0 * sec.canopyInfluence - (globalOffset * 1.5);
      const rainfall = Math.max(0.5, baselineRain + rainOffset);

      // Carbon index (ppm)
      const carbonOffset = 
        (globalOffset * 12) + 
        (emissionsCap / 100) * 220 * sec.indInfluence - 
        (reforestation / 100) * 110 * sec.canopyInfluence - 
        (cleanEnergy / 100) * 35 * sec.indInfluence;
      const carbon = Math.max(150, Math.round(baselineCarbon + carbonOffset));

      // Vegetation index (%)
      const vegetation = Math.min(100, Math.max(2, Math.round(
        baselineVeg + (reforestation / 100) * 35 * sec.canopyInfluence - (emissionsCap / 100) * 10 * sec.indInfluence
      )));

      // AQI
      const aqiOffset = 
        (emissionsCap / 100) * 130 * sec.indInfluence - 
        (reforestation / 100) * 40 * sec.canopyInfluence - 
        (cleanEnergy / 100) * 60 * sec.indInfluence;
      const aqi = Math.max(5, Math.round((sec.id === 2 || sec.id === 4 ? 140 : 40) + aqiOffset));

      return {
        ...sec,
        metrics: { temp, rainfall, carbon, vegetation, aqi }
      };
    });
  }, [appliedParams, realObservations]);

  // Aggregate averages
  const basinAverages = useMemo(() => {
    const total = sectors.reduce((acc, s) => {
      acc.temp += s.metrics.temp;
      acc.rainfall += s.metrics.rainfall;
      acc.carbon += s.metrics.carbon;
      acc.vegetation += s.metrics.vegetation;
      acc.aqi += s.metrics.aqi;
      return acc;
    }, { temp: 0, rainfall: 0, carbon: 0, vegetation: 0, aqi: 0 });

    const len = sectors.length;
    return {
      temp: total.temp / len,
      rainfall: total.rainfall / len,
      carbon: total.carbon / len,
      vegetation: total.vegetation / len,
      aqi: total.aqi / len
    };
  }, [sectors]);

  // Selected sector
  const selectedSector = useMemo(() => {
    return sectors.find(s => s.id === selectedSectorId) || null;
  }, [sectors, selectedSectorId]);

  // Historical forecast line chart coordinates (modified slightly for actual LST/SST labels)
  const historicalData = useMemo(() => {
    const { reforestation, cleanEnergy, emissionsCap, globalOffset } = appliedParams;
    const data = [];

    const tempSlope = (globalOffset * 0.02) + (emissionsCap / 100) * 0.025 - (reforestation / 100) * 0.012 - (cleanEnergy / 100) * 0.008;
    const rainSlope = (reforestation / 100) * 0.15 - (globalOffset * 0.08);

    for (let year = 2020; year <= 2050; year += 5) {
      const step = (year - 2020) / 5;
      const temp = 27.2 + step * tempSlope * 2.0;
      const rain = 16.5 + step * rainSlope * 2.5;
      const carbon = 415 + step * ((emissionsCap / 100) * 28 - (reforestation / 100) * 20 - (cleanEnergy / 100) * 8);

      data.push({
        year,
        temp: parseFloat(temp.toFixed(1)),
        rainfall: parseFloat(rain.toFixed(1)),
        carbon: Math.round(carbon),
        aqi: Math.max(10, Math.round(75 + step * ((emissionsCap / 100) * 10 - (cleanEnergy / 100) * 6)))
      });
    }
    return data;
  }, [appliedParams]);

  // Handle run simulation
  const handleRunSimulation = () => {
    setIsSimulating(true);
    setTimeout(() => {
      setAppliedParams({
        reforestation,
        cleanEnergy,
        emissionsCap,
        globalOffset
      });
      setIsSimulating(false);
    }, 2400);
  };

  // Mock Upload parsing routine
  const handleSimulateUpload = (fileName, fileType) => {
    setIsParsingFile(true);
    setUploadLog('Connecting to file system streams...\n');
    
    setTimeout(() => {
      setUploadLog(prev => prev + `Reading metadata for ${fileName}...\n`);
    }, 300);

    setTimeout(() => {
      if (fileType === 'hdf5') {
        setUploadLog(prev => prev + 'Found datasets: /IMG_LST [1200x1200], /Latitude, /Longitude\nScanning attributes... ScaleFactor: 0.08, Offset: 200.0\nCropping coordinates to target bounding box (18.0N - 19.5N, 72.5E - 74.0E)...\n');
      } else {
        setUploadLog(prev => prev + 'Recognized format: IMD 0.25 degree binary float array.\nRecord size: 69,660 bytes per day frame.\nFiltering missing flags (99.9) and mapping cells to Western India bounds...\n');
      }
    }, 800);

    setTimeout(() => {
      // Generate actual parsed observations offset based on product upload
      let obs;
      if (fileType === 'hdf5') {
        // High thermal readings for Mumbai region LST
        obs = BASE_SECTORS.map(s => ({
          ...s,
          temp: s.type === 'sea' ? 29.1 : (s.id === 2 ? 34.2 : 27.5),
          rainfall: s.baseRain,
          carbon: s.baseCarbon,
          vegetation: s.baseVeg
        }));
        setActiveFileDetails({
          name: fileName,
          type: 'INSAT-3DR Satellite LST Product (HDF5)',
          sensor: 'IMAGER L2B LST',
          cells: '48 cells parsed successfully'
        });
      } else {
        // Higher monsoon rainfall
        obs = BASE_SECTORS.map(s => ({
          ...s,
          temp: s.baseTemp,
          rainfall: s.baseRain * 1.4, // heavy rainfall seed
          carbon: s.baseCarbon,
          vegetation: s.baseVeg
        }));
        setActiveFileDetails({
          name: fileName,
          type: 'IMD Gridded Rainfall Binary Array (.bin)',
          sensor: 'IMD Pune Rain Grid (0.25 x 0.25)',
          cells: '36 cells parsed successfully'
        });
      }

      setRealObservations(obs);
      setDataSourceMode('real_obs');
      setIsParsingFile(false);
      setUploadLog(prev => prev + `SUCCESS: Ingested observation layer to digital twin grid. Metrics active.\n`);
    }, 1800);
  };

  const handleResetData = () => {
    setRealObservations(null);
    setDataSourceMode('simulated');
    setActiveFileDetails(null);
    setUploadLog('');
  };

  const windSpeed = Math.max(4, Math.min(24, 10 + (appliedParams.globalOffset * 3.5)));

  // Warning feeds
  useEffect(() => {
    const list = [];
    let count = 1;

    const mumb = sectors.find(s => s.id === 2);
    if (mumb && mumb.metrics.temp > 33) {
      list.push({
        id: count++,
        type: 'thermal',
        severity: 'critical',
        sectorId: 2,
        title: 'Mumbai Urban Heat Peak',
        message: `Mumbai Land Surface Temperature (LST) peak at ${mumb.metrics.temp.toFixed(1)}°C. High urban reflectivity.`,
        timestamp: '18:24:02'
      });
    }

    const bhira = sectors.find(s => s.id === 6);
    if (bhira && bhira.metrics.rainfall > 35) {
      list.push({
        id: count++,
        type: 'temp_spike',
        severity: 'warning',
        sectorId: 6,
        title: 'High Monsoon Precipitation',
        message: `Bhira Catchment reporting heavy grid rainfall (${bhira.metrics.rainfall.toFixed(1)} mm/day). Flood monitoring active.`,
        timestamp: '18:24:08'
      });
    }

    const seaSec = sectors.find(s => s.id === 3);
    if (seaSec && seaSec.metrics.temp > 29.5) {
      list.push({
        id: count++,
        type: 'thermal',
        severity: 'warning',
        sectorId: 3,
        title: 'Arabian Sea Warming',
        message: `Coastal SST exceeds marine threshold (${seaSec.metrics.temp.toFixed(1)}°C). High evaporation loops.`,
        timestamp: '18:24:12'
      });
    }

    setAlerts(list);
  }, [sectors]);

  return (
    <div className="min-h-screen flex flex-col font-sans">
      {/* HEADER */}
      <header className="glass-panel rounded-none border-t-0 border-x-0 border-b border-cyan-500/10 px-6 py-4 flex flex-wrap justify-between items-center bg-slate-950/60 z-20">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-lg bg-gradient-to-tr from-cyan-500 to-emerald-400 flex items-center justify-center shadow-lg shadow-cyan-500/20">
            <Gauge className="w-6 h-6 text-black" />
          </div>
          <div>
            <h1 className="tech-header text-xl font-black tracking-widest text-white">ECO-TWIN</h1>
            <p className="text-[10px] text-secondary font-tech">WESTERN INDIA CLIMATE DIGITAL TWIN CONSOLE</p>
          </div>
        </div>

        {/* Global averages */}
        <div className="flex gap-4 items-center mt-3 sm:mt-0 font-tech">
          <div className="bg-black/40 border border-white/5 px-3 py-1 rounded-md text-center">
            <div className="text-[9px] text-muted">MEAN SURFACE TEMP</div>
            <div className="text-sm font-bold text-neon-crimson">{basinAverages.temp.toFixed(1)}°C</div>
          </div>
          <div className="bg-black/40 border border-white/5 px-3 py-1 rounded-md text-center">
            <div className="text-[9px] text-muted">MONSOON RAINFALL</div>
            <div className="text-sm font-bold text-neon-blue">{basinAverages.rainfall.toFixed(1)} mm/d</div>
          </div>
          <div className="bg-black/40 border border-white/5 px-3 py-1 rounded-md text-center">
            <div className="text-[9px] text-muted">MEAN AQI</div>
            <div className="text-sm font-bold text-neon-emerald">{Math.round(basinAverages.aqi)}</div>
          </div>
          <div className="bg-black/40 border border-white/5 px-3 py-1 rounded-md text-center">
            <div className="text-[9px] text-muted">SOURCE MODE</div>
            <div className="text-[11px] font-bold text-neon-teal uppercase">
              {dataSourceMode === 'simulated' ? 'SIMULATED' : 'OBS LAYER ACTIVE'}
            </div>
          </div>
        </div>
      </header>

      {/* DASHBOARD GRID */}
      <main className="dashboard-grid flex-1">
        
        {/* LEFT COLUMN: PARAMETERS & FILE INGESTION */}
        <section className="flex flex-col gap-4 h-full">
          <div className="flex-1">
            <SimulationConsole 
              reforestation={reforestation}
              setReforestation={setReforestation}
              cleanEnergy={cleanEnergy}
              setCleanEnergy={setCleanEnergy}
              emissionsCap={emissionsCap}
              setEmissionsCap={setEmissionsCap}
              globalOffset={globalOffset}
              setGlobalOffset={setGlobalOffset}
              onRunSimulation={handleRunSimulation}
              isSimulating={isSimulating}
            />
          </div>

          {/* SATELLITE/BINARY UPLOADER PANEL */}
          <div className="glass-panel">
            <div className="flex items-center gap-2 mb-3 border-b border-white/5 pb-2">
              <Database className="w-4 h-4 text-neon-teal" />
              <div>
                <h3 className="tech-header text-xs font-bold">Real Observation Ingest</h3>
                <p className="text-[9px] text-secondary font-tech">MOSDAC / IMD GRID LOADER</p>
              </div>
            </div>

            {activeFileDetails ? (
              <div className="bg-emerald-500/5 border border-emerald-500/20 rounded-md p-3 mb-3">
                <div className="flex items-center gap-2 mb-1.5 text-neon-emerald font-semibold text-xs">
                  <CheckCircle2 className="w-4 h-4" />
                  DATASET LOADED SUCCESSFULLY
                </div>
                <div className="space-y-1 text-[10px] font-tech text-secondary">
                  <div><span className="text-muted">FILE:</span> {activeFileDetails.name}</div>
                  <div><span className="text-muted">PRODUCT:</span> {activeFileDetails.type}</div>
                  <div><span className="text-muted">GRID DETAILS:</span> {activeFileDetails.cells}</div>
                </div>
                <button 
                  onClick={handleResetData}
                  className="btn btn-secondary w-full py-1 text-[10px] mt-2.5"
                >
                  Unload Grid Layer
                </button>
              </div>
            ) : (
              <div className="space-y-2 mb-3">
                <p className="text-[10px] text-secondary leading-tight">
                  Simulate uploading raw product files from ISRO MOSDAC and IMD Pune to parse values inside bounding coordinates.
                </p>
                <div className="grid grid-cols-2 gap-1.5">
                  <button 
                    onClick={() => handleSimulateUpload('3RIMG_L2B_LST_2026180.hdf5', 'hdf5')}
                    disabled={isParsingFile}
                    className="btn btn-secondary px-1.5 py-2 text-[10px] flex flex-col items-center gap-1 text-center"
                  >
                    <Upload className="w-4 h-4 text-neon-blue" />
                    Load INSAT LST [HDF5]
                  </button>
                  <button 
                    onClick={() => handleSimulateUpload('IMD_Rainfall_0.25_2026180.bin', 'bin')}
                    disabled={isParsingFile}
                    className="btn btn-secondary px-1.5 py-2 text-[10px] flex flex-col items-center gap-1 text-center"
                  >
                    <Upload className="w-4 h-4 text-neon-teal" />
                    Load IMD Rain [BIN]
                  </button>
                </div>
              </div>
            )}

            {/* Parser logs */}
            {uploadLog && (
              <div className="bg-black/60 border border-white/5 rounded p-2 font-mono text-[9px] text-secondary h-[80px] overflow-y-auto">
                {uploadLog.split('\n').map((line, idx) => (
                  <div key={idx} className={line.startsWith('SUCCESS') ? 'text-neon-emerald' : ''}>{line}</div>
                ))}
              </div>
            )}
          </div>
        </section>

        {/* CENTER COLUMN: MAP & CHARTS */}
        <section className="flex flex-col gap-4 h-full">
          <div className="flex-1 min-h-[480px]">
            <DigitalTwinMap 
              sectors={sectors}
              selectedSectorId={selectedSectorId}
              setSelectedSectorId={setSelectedSectorId}
              activeOverlay={activeOverlay}
              setActiveOverlay={setActiveOverlay}
              windSpeed={windSpeed}
            />
          </div>

          <div>
            <DataDashboard 
              historicalData={historicalData}
              selectedSector={selectedSector}
              basinAverages={basinAverages}
            />
          </div>
        </section>

        {/* RIGHT COLUMN: ALERTS & AI ADVISOR */}
        <section className="flex flex-col gap-4 h-full">
          <div>
            <AnomalyFeed 
              alerts={alerts}
              onSelectSector={setSelectedSectorId}
            />
          </div>

          <div className="flex-1">
            <AIAdvisor 
              selectedSector={selectedSector}
              sectors={sectors}
              reforestation={appliedParams.reforestation}
              cleanEnergy={appliedParams.cleanEnergy}
              emissionsCap={appliedParams.emissionsCap}
              globalOffset={appliedParams.globalOffset}
            />
          </div>
        </section>

      </main>

      {/* FOOTER */}
      <footer className="glass-panel rounded-none border-b-0 border-x-0 border-t border-cyan-500/10 px-6 py-2 bg-slate-950/80 text-[10px] text-secondary font-tech flex justify-between items-center z-20">
        <div className="flex items-center gap-4">
          <span className="flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
            ACTIVE BBOX: [18.0°N - 19.5°N, 72.5°E - 74.0°E]
          </span>
          <span>SPATIAL COUPLER: ACTIVE</span>
        </div>
        <div>
          <span>MOSDAC & IMD ECO-GRID INTEGRATION</span>
        </div>
      </footer>
    </div>
  );
}
