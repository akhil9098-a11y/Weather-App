import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, Terminal, HelpCircle } from 'lucide-react';

export default function AIAdvisor({ 
  selectedSector, 
  sectors, 
  reforestation, 
  cleanEnergy, 
  emissionsCap,
  globalOffset 
}) {
  const [messages, setMessages] = useState([
    {
      id: 1,
      sender: 'assistant',
      text: `### Climate AI Advisor Initialized
I am connected to the **Western India Digital Twin** (Bounding Box: 18.0°N-19.5°N, 72.5°E-74.0°E). I ingest active satellite **INSAT-3DR LST/SST** feeds and **IMD Gridded Rainfall** products.

**Select a diagnostic preset or type a question about regional climate patterns:**`
    }
  ]);
  const [inputText, setInputText] = useState('');
  const chatEndRef = useRef(null);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // NLP simulated response engine mapped to Western India datasets
  const generateResponse = (query) => {
    const q = query.toLowerCase();
    
    // Sector-specific telemetry summary helper
    const activeSectorText = selectedSector 
      ? `Sector ${selectedSector.id} (${selectedSector.name}) is currently active. Telemetry reads: Temp is **${selectedSector.metrics.temp.toFixed(1)}°C** (${selectedSector.type === 'sea' ? 'SST' : 'LST'}), Rainfall is **${selectedSector.metrics.rainfall.toFixed(1)} mm/day**, Carbon Index is **${selectedSector.metrics.carbon} ppm**, and Canopy Cover is **${selectedSector.metrics.vegetation}%**.`
      : "No individual grid sector is selected. I am compiling bounding averages across the Konkan Coast.";

    const averagesText = `Basin-wide policies: Reforestation: **${reforestation}%**, Clean Grid: **${cleanEnergy}%**, Emissions Cap: **${emissionsCap}%**, Temp Offset: **+${globalOffset.toFixed(1)}°C**.`;

    if (q.includes('diagnostic') || q.includes('report') || q.includes('status')) {
      const hotSectors = sectors.filter(s => s.metrics.temp > 32);
      const rainSectors = sectors.filter(s => s.metrics.rainfall > 25);
      
      const criticalStatus = hotSectors.length > 0
        ? `⚠️ **Thermal Anomaly Alert**: ${hotSectors.map(s => `Sector ${s.id} (${s.name})`).join(', ')} exceed LST thresholds of 32°C due to concrete solar absorption.`
        : `✅ **Thermal Baselines**: All sectors are operating within standard regional thermal ranges.`;

      const rainStatus = rainSectors.length > 0
        ? `🌧️ **High Precipitation Detected**: Catchment zones (e.g. ${rainSectors.map(s => s.name).join(', ')}) registering rainfall >25 mm/day. Soil saturation risks high.`
        : `💧 **Precipitation**: Baseline monsoon showers.`;

      return `### Bounding Box Diagnostic Report
${criticalStatus}
${rainStatus}

**Policy and Ingestion Context:**
* ${averagesText}
* ${activeSectorText}

**AI Action Plan:**
1. ${emissionsCap > 60 ? "🔴 **Urban Heat Island Core**: High emissions cap (${emissionsCap}%) accelerates concrete heat loading in Mumbai (SEC-02). Reduce cap below 45%." : "🟢 **Emissions Controls**: Stable cap."}
2. ${reforestation < 40 ? "🌱 **Catchment Forest Depletion**: Western Ghats canopy is under 40%. Runoff mitigation is weak. Increase Reforestation sliders to stabilize Ghats catchments." : "🟢 **Ghats Forest Sinks**: Canopy density is healthy."}
3. ${cleanEnergy < 50 ? "🟡 **Fossil Grid Dependence**: Local thermal generation adds to city exhaust. Recommend increasing Clean Grid Share to >60%." : "🟢 **Grid Transition**: Clean energy share is excellent."}`;
    }

    if (q.includes('mumbai') || q.includes('heat island') || q.includes('urban') || q.includes('lst')) {
      const mumb = sectors.find(s => s.id === 2);
      return `### Sector 02 (Mumbai Metropolitan Area) Heat Island Analysis
Active INSAT-3DR LST reading: **${mumb.metrics.temp.toFixed(1)}°C** (Land Surface Temperature).

**Thermal Factors:**
- Densely clustered commercial towers with high solar retention (Albedo: <0.15).
- Low vegetation canopy fraction (currently **${mumb.metrics.vegetation}%**).
- Waste heat from vehicular cooling systems.

**Recommended Interventions:**
1. **Cool Roof Mandate**: Enforce white-reflective coatings to reduce albedo temperatures.
2. **Increase Canopy Corridors**: Implement urban forestry in Sector 2, pushing reforestation sliders above **50%** to generate shading.
3. **Impose Industrial Heat Cap**: Restrict Sector 4 industrial exhausts (current cap: **${emissionsCap}%**).`;
    }

    if (q.includes('rainfall') || q.includes('monsoon') || q.includes('rain') || q.includes('bhira')) {
      const bhira = sectors.find(s => s.id === 6);
      return `### Western Ghats Monsoon Rainfall Analysis
IMD Gridded Rainfall reports **${bhira.metrics.rainfall.toFixed(1)} mm/day** in the Bhira Catchment (Sector 6).

**Precipitation Modeling:**
- Monsoon flow intercepts Western Ghats highlands, causing heavy orographic rainfall.
- Reforestation rate is at **${reforestation}%**. High canopy density (**${bhira.metrics.vegetation}%**) slows down storm runoff and replenishes groundwater reserves, mitigating landslide risks.

**Precipitation Guidance:**
- **At Reforestation < 30%**: Catchment soils suffer high erosion under heavy rainfall.
- **Action**: Enforce afforestation near hydro reservoirs to avoid silt accumulation and flash runoffs.`;
    }

    if (q.includes('arabian sea') || q.includes('sst') || q.includes('sea') || q.includes('marine')) {
      const sstSec = sectors.find(s => s.id === 3);
      return `### Coastal Arabian Sea SST Analysis
INSAT Sea Surface Temperature (SST) reading: **${sstSec.metrics.temp.toFixed(1)}°C**.

**Marine Prognosis:**
- Warming trends in the Arabian Sea (SST >28.5°C) feed moisture loops, increasing the frequency of severe cyclonic events in the Konkan Coast.
- Clean grid transition (currently **${cleanEnergy}%**) reduces thermal plant cooling discharge into coastal waters, helping buffer local marine ecosystems.`;
    }

    if (q.includes('ghats') || q.includes('forest') || q.includes('canopy') || q.includes('sink')) {
      const ghats = sectors.find(s => s.id === 5);
      return `### Sector 05 (Western Ghats Canopy) Conservation Model
The Ghats canopy acts as the primary carbon sink for the Konkan region.
Current stats: Vegetation density is **${ghats.metrics.vegetation}%**, Carbon index is **${ghats.metrics.carbon} ppm**.

**Conservation Priorities:**
1. **Target Canopy Cover > 80%**: Achieved by maintaining reforestation rates above **60%** (current: **${reforestation}%**).
2. **Buffer Industrial Spillage**: Reduce the Thane Industrial emissions cap below **40%** to prevent chemical leaf canopy damage.
3. **Microclimate Shielding**: Forest canopy cools local LST to **${ghats.metrics.temp.toFixed(1)}°C** (compared to Mumbai's LST of **${sectors.find(s => s.id === 2).metrics.temp.toFixed(1)}°C**).`;
    }

    // Default reply
    return `### INSAT/IMD Digital Twin Query Logged
Received: "${query}"

**Active Indian West Coast Grid Context:**
* ${activeSectorText}
* ${averagesText}

*Try clicking suggestions below or ask about: "Mumbai Heat Island", "Ghats Canopy", "IMD Rainfall", or "Arabian Sea SST".*`;
  };

  const handleSend = (e) => {
    e?.preventDefault();
    if (!inputText.trim()) return;

    const userMessage = {
      id: Date.now(),
      sender: 'user',
      text: inputText
    };

    setMessages(prev => [...prev, userMessage]);
    setInputText('');

    setTimeout(() => {
      const responseText = generateResponse(userMessage.text);
      setMessages(prev => [...prev, {
        id: Date.now() + 1,
        sender: 'assistant',
        text: responseText
      }]);
    }, 600);
  };

  const triggerQuickQuery = (query) => {
    setInputText(query);
    setTimeout(() => {
      const userMessage = {
        id: Date.now(),
        sender: 'user',
        text: query
      };
      setMessages(prev => [...prev, userMessage]);
      const responseText = generateResponse(query);
      setMessages(prev => [...prev, {
        id: Date.now() + 1,
        sender: 'assistant',
        text: responseText
      }]);
    }, 100);
  };

  // Convert custom simulated markdown response to HTML safely
  const formatMarkdown = (text) => {
    return text.split('\n').map((line, i) => {
      // Headers
      if (line.startsWith('### ')) {
        return <h3 key={i} className="text-xs font-bold font-tech text-neon-blue mt-3 mb-1.5 uppercase">{line.replace('### ', '')}</h3>;
      }
      // Bold Markdown tags
      let formattedLine = line;
      const boldRegex = /\*\*(.*?)\*\*/g;
      const parts = [];
      let lastIndex = 0;
      let match;
      
      while ((match = boldRegex.exec(line)) !== null) {
        if (match.index > lastIndex) {
          parts.push(line.substring(lastIndex, match.index));
        }
        parts.push(<strong key={match.index} className="text-white">{match[1]}</strong>);
        lastIndex = boldRegex.lastIndex;
      }
      if (lastIndex < line.length) {
        parts.push(line.substring(lastIndex));
      }

      const content = parts.length > 0 ? parts : formattedLine;

      // Bullet points
      if (line.startsWith('* ') || line.startsWith('- ')) {
        return (
          <li key={i} className="list-disc ml-4 text-[11px] text-secondary leading-normal">
            {typeof content === 'string' ? content.substring(2) : content}
          </li>
        );
      }
      if (line.match(/^\d+\.\s/)) {
        return (
          <li key={i} className="list-decimal ml-4 text-[11px] text-secondary leading-normal">
            {typeof content === 'string' ? content.replace(/^\d+\.\s/, '') : content}
          </li>
        );
      }
      
      return line.trim() ? <p key={i} className="text-[11px] leading-relaxed text-secondary mb-1.5">{content}</p> : <div key={i} className="h-1.5" />;
    });
  };

  return (
    <div className="glass-panel flex flex-col h-full chat-container" style={{ minHeight: '380px' }}>
      {/* Header */}
      <div className="flex items-center gap-2 mb-3 border-b border-white/5 pb-2">
        <Bot className="w-5 h-5 text-neon-teal" />
        <div>
          <h2 className="tech-header text-xs font-bold">Climate AI Advisor</h2>
          <p className="text-[9px] text-secondary font-tech font-bold text-neon-teal">LOCAL ANALYSIS NETWORK</p>
        </div>
      </div>

      {/* Messages Window */}
      <div className="chat-messages">
        {messages.map((msg) => (
          <div 
            key={msg.id}
            className={`chat-bubble ${msg.sender === 'user' ? 'user' : 'assistant'}`}
          >
            {msg.sender === 'assistant' ? (
              <div>
                {formatMarkdown(msg.text)}
              </div>
            ) : (
              <p className="text-xs">{msg.text}</p>
            )}
          </div>
        ))}
        <div ref={chatEndRef} />
      </div>

      {/* Quick Queries Buttons */}
      <div className="flex flex-wrap gap-1 mb-2">
        <button 
          onClick={() => triggerQuickQuery('Run diagnostic report')}
          className="text-[9px] bg-white/5 border border-white/10 hover:border-cyan-500/35 hover:bg-cyan-500/5 px-2 py-1 rounded text-secondary hover:text-white font-tech transition-colors duration-200"
        >
          Diagnostic Report
        </button>
        <button 
          onClick={() => triggerQuickQuery('How to optimize Mumbai heat island?')}
          className="text-[9px] bg-white/5 border border-white/10 hover:border-cyan-500/35 hover:bg-cyan-500/5 px-2 py-1 rounded text-secondary hover:text-white font-tech transition-colors duration-200"
        >
          Mumbai Heat Island
        </button>
        <button 
          onClick={() => triggerQuickQuery('Suggest Western Ghats forest conservation strategy')}
          className="text-[9px] bg-white/5 border border-white/10 hover:border-cyan-500/35 hover:bg-cyan-500/5 px-2 py-1 rounded text-secondary hover:text-white font-tech transition-colors duration-200"
        >
          Western Ghats Sinks
        </button>
      </div>

      {/* Input controls */}
      <form onSubmit={handleSend} className="chat-input-wrapper">
        <input 
          type="text"
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          placeholder="Ask about LST, SST, rain observations..."
          className="chat-input font-tech"
        />
        <button 
          type="submit" 
          className="btn btn-primary px-3 py-2 flex items-center justify-center"
          title="Send message"
        >
          <Send className="w-3.5 h-3.5" />
        </button>
      </form>
    </div>
  );
}
