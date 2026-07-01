import React, { useEffect, useRef, useState } from 'react';
import { Search, Compass, RefreshCw, Shield, Map, Eye } from 'lucide-react';

export default function DigitalTwinMap({ 
  sectors, 
  selectedSectorId, 
  setSelectedSectorId, 
  activeOverlay, 
  setActiveOverlay, 
  windSpeed 
}) {
  const mapRef = useRef(null);
  const [mapInstance, setMapInstance] = useState(null);
  const [googleLoaded, setGoogleLoaded] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [isSearching, setIsSearching] = useState(false);
  
  // Live center coordinates & Open-Meteo weather API state
  const [mapCenter, setMapCenter] = useState({ lat: 18.75, lng: 73.25 });
  const [isOutsideGrid, setIsOutsideGrid] = useState(false);
  const [liveData, setLiveData] = useState({ temp: null, rain: null, humidity: null, isFetching: false, error: false });

  // Debounced live weather fetch from Open-Meteo API
  useEffect(() => {
    setLiveData(prev => ({ ...prev, isFetching: true, error: false }));
    
    const fetchLiveData = async () => {
      try {
        const response = await fetch(
          `https://api.open-meteo.com/v1/forecast?latitude=${mapCenter.lat}&longitude=${mapCenter.lng}&current=temperature_2m,precipitation,relative_humidity_2m`
        );
        if (!response.ok) throw new Error('API error');
        const data = await response.json();
        if (data && data.current) {
          setLiveData({
            temp: data.current.temperature_2m,
            rain: data.current.precipitation,
            humidity: data.current.relative_humidity_2m,
            isFetching: false,
            error: false
          });
        }
      } catch (err) {
        console.warn('Open-Meteo fetch failed. Falling back to estimates.', err);
        setLiveData(prev => ({ ...prev, isFetching: false, error: true }));
      }
    };

    const debounceTimer = setTimeout(() => {
      fetchLiveData();
    }, 600); // 600ms debounce

    return () => clearTimeout(debounceTimer);
  }, [mapCenter.lat, mapCenter.lng]);

  // References to the Google Maps rectangles to update colors dynamically
  const rectanglesRef = useRef([]);

  // Load Google Maps Script dynamically
  useEffect(() => {
    if (window.google && window.google.maps) {
      setGoogleLoaded(true);
      return;
    }

    // Prevent multiple script tags
    const existingScript = document.getElementById('google-maps-sdk');
    if (existingScript) {
      const checkLoaded = setInterval(() => {
        if (window.google && window.google.maps) {
          setGoogleLoaded(true);
          clearInterval(checkLoaded);
        }
      }, 100);
      return;
    }

    const script = document.createElement('script');
    script.id = 'google-maps-sdk';
    script.src = `https://maps.googleapis.com/maps/api/js?v=weekly`;
    script.async = true;
    script.defer = true;
    script.onload = () => setGoogleLoaded(true);
    document.head.appendChild(script);
  }, []);

  // Initialize Map
  useEffect(() => {
    if (!googleLoaded || !mapRef.current || mapInstance) return;

    const map = new window.google.maps.Map(mapRef.current, {
      center: { lat: 18.75, lng: 73.25 },
      zoom: 9,
      mapTypeId: window.google.maps.MapTypeId.HYBRID, // Satellite with labels
      mapTypeControl: true,
      fullscreenControl: false,
      streetViewControl: false,
      styles: [
        { elementType: 'geometry', stylers: [{ color: '#1d2c4d' }] },
        { elementType: 'labels.text.fill', stylers: [{ color: '#8ec3b9' }] },
        { elementType: 'labels.text.stroke', stylers: [{ color: '#1a3646' }] }
      ]
    });

    // Add drag and zoom listeners to profile coordinates
    map.addListener('center_changed', () => {
      const center = map.getCenter();
      const lat = center.lat();
      const lng = center.lng();
      setMapCenter({ lat, lng });

      // Check if center is outside our default digital twin grid (18.0 to 19.5, 72.5 to 74.0)
      const outside = lat < 18.0 || lat > 19.5 || lng < 72.5 || lng > 74.0;
      setIsOutsideGrid(outside);
    });

    setMapInstance(map);
  }, [googleLoaded, mapInstance]);

  // Calculate sector boundaries based on 3x3 layout
  const getSectorBounds = (id) => {
    const idx = id - 1;
    const col = idx % 3;
    const row = Math.floor(idx / 3);
    
    // Bounds: Lat: 18.0N - 19.5N, Lon: 72.5E - 74.0E
    const north = 19.5 - row * 0.5;
    const south = 19.5 - (row + 1) * 0.5;
    const west = 72.5 + col * 0.5;
    const east = 72.5 + (col + 1) * 0.5;
    
    return { north, south, west, east };
  };

  // Determine overlay color mapping
  const getOverlayColor = (sector, overlay) => {
    if (!overlay) return { fill: 'rgba(255,255,255,0.05)', stroke: 'rgba(255,255,255,0.2)' };
    
    switch (overlay) {
      case 'thermal': {
        const temp = sector.metrics.temp;
        const intensity = Math.min(Math.max((temp - 20) / 18, 0), 1);
        // Gradient from blue to red
        const r = Math.round(150 + intensity * 105);
        const g = Math.round(50 * (1 - intensity));
        const b = Math.round(255 * (1 - intensity));
        return {
          fill: `rgb(${r}, ${g}, ${b})`,
          stroke: `rgb(${r}, ${g}, ${b})`
        };
      }
      case 'rainfall': {
        const rain = sector.metrics.rainfall;
        const intensity = Math.min(Math.max(rain / 35, 0), 1);
        return {
          fill: '#00f2fe',
          stroke: '#00f2fe',
          opacity: intensity * 0.55
        };
      }
      case 'carbon': {
        const carbon = sector.metrics.carbon;
        const intensity = Math.min(Math.max((carbon - 350) / 400, 0), 1);
        const r = Math.round(110 + intensity * 145);
        const b = Math.round(180 + intensity * 75);
        return {
          fill: `rgb(${r}, 20, ${b})`,
          stroke: `rgb(${r}, 20, ${b})`
        };
      }
      case 'vegetation': {
        const veg = sector.metrics.vegetation;
        const intensity = veg / 100;
        return {
          fill: '#05c46b',
          stroke: '#05c46b',
          opacity: intensity * 0.6
        };
      }
      default:
        return { fill: 'rgba(255,255,255,0.05)', stroke: 'rgba(255,255,255,0.2)' };
    }
  };

  // Render or Update Sector Overlays on Map
  useEffect(() => {
    if (!mapInstance || !window.google) return;

    // Clear existing rectangles
    rectanglesRef.current.forEach(rect => rect.setMap(null));
    rectanglesRef.current = [];

    // Draw new rectangles
    sectors.forEach((sec) => {
      const bounds = getSectorBounds(sec.id);
      const isSelected = sec.id === selectedSectorId;
      const colors = getOverlayColor(sec, activeOverlay);
      
      const rect = new window.google.maps.Rectangle({
        bounds: {
          north: bounds.north,
          south: bounds.south,
          east: bounds.east,
          west: bounds.west
        },
        map: mapInstance,
        fillColor: colors.fill,
        fillOpacity: isSelected ? 0.55 : (colors.opacity || 0.25),
        strokeColor: isSelected ? '#00f2fe' : colors.stroke,
        strokeOpacity: isSelected ? 0.9 : 0.4,
        strokeWeight: isSelected ? 3 : 1,
        clickable: true
      });

      // Click listener to select sector in App state
      rect.addListener('click', () => {
        setSelectedSectorId(sec.id);
      });

      rectanglesRef.current.push(rect);
    });

  }, [mapInstance, sectors, selectedSectorId, activeOverlay]);

  // Geocoding query using OpenStreetMap Nominatim (Free, no keys required)
  const handleLocationSearch = async (e) => {
    e?.preventDefault();
    if (!searchQuery.trim() || !mapInstance) return;

    setIsSearching(true);
    try {
      const response = await fetch(
        `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(searchQuery)}`
      );
      const data = await response.json();
      
      if (data && data.length > 0) {
        const { lat, lon } = data[0];
        const newLat = parseFloat(lat);
        const newLng = parseFloat(lon);
        
        // Center Map on coordinates
        mapInstance.setCenter({ lat: newLat, lng: newLng });
        mapInstance.setZoom(11);
      } else {
        alert('Location not found. Please try a different query (e.g. New Delhi, Pune, Mumbai)');
      }
    } catch (err) {
      console.error('Geocoding error:', err);
    } finally {
      setIsSearching(false);
    }
  };

  const handleResetToGrid = () => {
    if (!mapInstance) return;
    mapInstance.setCenter({ lat: 18.75, lng: 73.25 });
    mapInstance.setZoom(9);
  };

  // Estimate coordinates telemetry when panned outside Mumbai-Pune grid
  const estimateGeoTelemetry = () => {
    const lat = mapCenter.lat;
    const lng = mapCenter.lng;
    
    // Simple math model based on latitude (colder north/south, warmer at equator)
    // and proximity to ocean (mocked values)
    const equatorDistFactor = Math.abs(lat) / 90; // 0 at equator, 1 at pole
    const baseTemp = 32.5 - equatorDistFactor * 25; // 32.5C at equator, 7.5C at pole
    
    const estimatedLST = baseTemp + windSpeed * 0.1;
    const estimatedRain = Math.max(1.2, 22.0 - Math.abs(lat - 15) * 0.8);
    const estimatedCarbon = Math.round(412 + (lat * 0.2));

    return {
      temp: estimatedLST,
      rainfall: estimatedRain,
      carbon: estimatedCarbon
    };
  };

  const estimatedMetrics = estimateGeoTelemetry();

  return (
    <div className="glass-panel relative flex flex-col h-full overflow-hidden" style={{ minHeight: '480px' }}>
      
      {/* MAP HEADER */}
      <div className="flex flex-wrap justify-between items-center mb-3 gap-2 z-10">
        <div>
          <h2 className="tech-header text-lg font-bold">Interactive Satellite Twin</h2>
          <p className="text-xs text-secondary font-tech">GOOGLE MAPS SATELLITE ENGINE</p>
        </div>

        {/* Dynamic Overlay Control */}
        <div className="flex gap-1 bg-black/40 p-1 rounded-md border border-white/5">
          {['thermal', 'rainfall', 'carbon', 'vegetation'].map((mode) => (
            <button 
              key={mode}
              className={`btn px-2.5 py-1 text-xs capitalize ${activeOverlay === mode ? 'btn-active' : 'btn-secondary'}`}
              onClick={() => setActiveOverlay(activeOverlay === mode ? null : mode)}
            >
              {mode === 'thermal' ? 'LST/SST' : mode}
            </button>
          ))}
        </div>
      </div>

      {/* MAP RENDER CONTAINER */}
      <div className="relative flex-1 w-full rounded-lg overflow-hidden border border-white/5 bg-slate-950">
        
        {/* GEOLOCATION SEARCH BAR */}
        <form 
          onSubmit={handleLocationSearch} 
          className="absolute top-3 left-3 right-3 z-10 flex gap-1.5 max-w-[420px]"
        >
          <div className="relative flex-1">
            <Search className="absolute left-3 top-2.5 w-4 h-4 text-muted" />
            <input 
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search global locations (e.g. Pune, Delhi, Paris)..."
              className="chat-input pl-9 w-full bg-slate-950/90 border border-cyan-500/25 backdrop-blur-md rounded-md py-2 text-xs shadow-xl text-white outline-none"
            />
          </div>
          <button 
            type="submit"
            disabled={isSearching}
            className="btn btn-primary px-3 py-2 text-xs"
          >
            {isSearching ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : 'Go'}
          </button>
        </form>

        {googleLoaded ? (
          <div ref={mapRef} className="w-full h-full" style={{ minHeight: '380px' }} />
        ) : (
          <div className="w-full h-full flex flex-col items-center justify-center text-center p-8 bg-slate-950">
            <RefreshCw className="w-10 h-10 text-cyan-400 animate-spin mb-3" />
            <p className="text-sm font-tech text-white">INITIALIZING GOOGLE MAPS SDK...</p>
            <p className="text-xs text-secondary mt-1">Connecting to global GIS servers</p>
          </div>
        )}

        {/* MAP-CENTER COORDINATES PROFILER & LIVE WEATHER API */}
        <div className="absolute bottom-3 left-3 z-10 glass-panel bg-slate-950/90 border-cyan-500/20 backdrop-blur-md p-3 rounded-lg shadow-2xl max-w-[280px]">
          <div className="flex items-center gap-1.5 border-b border-white/5 pb-1.5 mb-2">
            <Compass className="w-4 h-4 text-neon-teal animate-spin-slow" />
            <span className="font-tech text-xs text-white uppercase font-bold">
              {isOutsideGrid ? 'Coordinates Profiler' : 'Twin Grid Center'}
            </span>
          </div>

          <div className="space-y-1 text-[10px] font-tech text-secondary">
            <div className="flex justify-between">
              <span>LATITUDE:</span>
              <span className="text-white">{mapCenter.lat.toFixed(4)}°N</span>
            </div>
            <div className="flex justify-between">
              <span>LONGITUDE:</span>
              <span className="text-white">{mapCenter.lng.toFixed(4)}°E</span>
            </div>

            {/* LIVE API TELEMETRY SECTION */}
            <div className="pt-1.5 border-t border-white/5 mt-1.5 space-y-1">
              <div className="text-[9px] text-neon-teal font-semibold flex justify-between items-center mb-1">
                <span>🛰️ LIVE SATELLITE WEATHER:</span>
                {liveData.isFetching && <span className="h-1.5 w-1.5 rounded-full bg-cyan-400 animate-ping" />}
              </div>
              <div className="flex justify-between">
                <span>TEMP:</span>
                <span className="text-neon-crimson font-bold">
                  {liveData.isFetching ? 'Loading...' : (liveData.temp !== null ? `${liveData.temp.toFixed(1)}°C` : `${estimatedMetrics.temp.toFixed(1)}°C*`)}
                </span>
              </div>
              <div className="flex justify-between">
                <span>RAIN RATE:</span>
                <span className="text-neon-blue font-bold">
                  {liveData.isFetching ? 'Loading...' : (liveData.rain !== null ? `${liveData.rain.toFixed(1)} mm` : `${estimatedMetrics.rainfall.toFixed(1)} mm*`)}
                </span>
              </div>
              <div className="flex justify-between">
                <span>HUMIDITY:</span>
                <span className="text-neon-green font-bold">
                  {liveData.isFetching ? 'Loading...' : (liveData.humidity !== null ? `${liveData.humidity}%` : '68%*')}
                </span>
              </div>
              {liveData.error && <div className="text-[8px] text-rose-500 font-mono">* API Fail: using estimates</div>}
            </div>
            
            {!isOutsideGrid && (
              <div className="text-[9px] text-neon-emerald font-semibold pt-1.5 border-t border-dashed border-white/5 mt-1.5">
                BOUNDING GRID ACTIVE: SELECT SECTORS
              </div>
            )}
          </div>

          {isOutsideGrid && (
            <button 
              onClick={handleResetToGrid}
              className="btn btn-primary w-full py-1 text-[9px] mt-2.5 flex items-center justify-center gap-1.5"
            >
              <Map className="w-3 h-3" />
              Reset view to Twin Grid
            </button>
          )}
        </div>
      </div>
      
      {/* Footer info */}
      <div className="mt-2 flex justify-between items-center text-[10px] text-muted font-tech">
        <span>INTERACTIVE LAYER OPACITY: 35%</span>
        <span>GEOGRAPHIC DATASTREAM SOURCE: OSM NOMINATIM</span>
      </div>
    </div>
  );
}
