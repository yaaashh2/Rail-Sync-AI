import React, { useState, useEffect } from 'react';
import { Activity, AlertTriangle, CheckCircle, Clock, Map as MapIcon, Settings, Train } from 'lucide-react';
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet';
import 'leaflet/dist/leaflet.css'; // This is critical for the map to look right!

const API_BASE_URL = import.meta.env.VITE_API_URL || '';

const Dashboard = () => {
  // State to toggle between Dashboard and Map
  const [activeTab, setActiveTab] = useState('dashboard');

  const [stats, setStats] = useState({
    downtimeSaved: "Loading...",
    moneySaved: "Loading...",
    activeBlocks: 0,
    criticalAlerts: 0
  });

  const [schedule, setSchedule] = useState([]);

  const fetchLiveData = () => {
    fetch(`${API_BASE_URL}/api/stats`)
      .then(res => res.json())
      .then(data => setStats(data))
      .catch(err => console.error("Ensure Python backend is running", err));

    fetch(`${API_BASE_URL}/api/schedule`)
      .then(res => res.json())
      .then(data => setSchedule(data))
      .catch(err => console.error("Ensure Python backend is running", err));
  };

  useEffect(() => {
    fetchLiveData();
  }, []);

  return (
    <div className="min-h-screen bg-slate-900 flex text-slate-100 font-sans w-full">
      
      {/* SIDEBAR */}
      <div className="w-64 bg-slate-800 border-r border-slate-700 p-6 flex flex-col gap-6 shadow-2xl z-10">
        <div className="flex items-center gap-3 text-2xl font-bold text-blue-400">
          <Train className="w-8 h-8" />
          <span>RailSync AI</span>
        </div>
        <nav className="flex flex-col gap-4 mt-8">
          <button 
            onClick={() => setActiveTab('dashboard')}
            className={`flex items-center gap-3 p-3 rounded-lg w-full text-left transition ${activeTab === 'dashboard' ? 'text-blue-400 bg-blue-900/30' : 'text-slate-400 hover:text-slate-100'}`}>
            <Activity className="w-5 h-5"/> Live War Room
          </button>
          <button 
            onClick={() => setActiveTab('map')}
            className={`flex items-center gap-3 p-3 rounded-lg w-full text-left transition ${activeTab === 'map' ? 'text-blue-400 bg-blue-900/30' : 'text-slate-400 hover:text-slate-100'}`}>
            <MapIcon className="w-5 h-5"/> GIS Map View
          </button>
        </nav>
      </div>

      {/* MAIN CONTENT AREA */}
      <div className="flex-1 p-8 overflow-y-auto">
        
        {/* HEADER */}
        <header className="flex justify-between items-center mb-10">
          <div>
            <h1 className="text-3xl font-bold">Zone 4: Master Scheduling Control</h1>
            <p className="text-slate-400 mt-1">Live optimization running. Last synced: Just now</p>
          </div>
          <button 
            onClick={fetchLiveData}
            className="bg-red-600 hover:bg-red-500 text-white px-6 py-3 rounded-lg font-bold shadow-lg shadow-red-900/50 transition flex items-center gap-2 animate-pulse">
            <AlertTriangle className="w-5 h-5" /> Simulate Train Delay
          </button>
        </header>

        {/* CONDITIONALLY RENDER DASHBOARD OR MAP */}
        {activeTab === 'dashboard' ? (
          <>
            {/* STATS CARDS */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-10">
              <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 shadow-lg">
                <div className="text-slate-400 mb-2 font-semibold">Est. Downtime Saved</div>
                <div className="text-3xl font-black text-green-400">{stats.downtimeSaved}</div>
              </div>
              <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 shadow-lg">
                <div className="text-slate-400 mb-2 font-semibold">Cost Optimization (Est.)</div>
                <div className="text-3xl font-black text-green-400">{stats.moneySaved}</div>
              </div>
              <div className="bg-slate-800 p-6 rounded-xl border border-slate-700 shadow-lg">
                <div className="text-slate-400 mb-2 font-semibold">Active Multi-Dept Blocks</div>
                <div className="text-3xl font-black text-blue-400">{stats.activeBlocks}</div>
              </div>
              <div className="bg-slate-800 p-6 rounded-xl border border-red-900/50 shadow-lg relative overflow-hidden">
                <div className="text-slate-400 mb-2 font-semibold">Critical Tasks Pending</div>
                <div className="text-3xl font-black text-red-500">{stats.criticalAlerts}</div>
              </div>
            </div>

            {/* SCHEDULE TIMELINE TABLE */}
            <h2 className="text-xl font-bold mb-6 flex items-center gap-2">
              <Clock className="text-blue-400"/> Optimized Block Allocations (Next 24h)
            </h2>
            <div className="bg-slate-800 rounded-xl border border-slate-700 shadow-lg overflow-hidden">
              <table className="w-full text-left">
                <thead className="bg-slate-900 text-slate-400 uppercase text-xs font-semibold">
                  <tr>
                    <th className="p-4">Time Window</th>
                    <th className="p-4">Location / Corridor</th>
                    <th className="p-4">Task / Dept</th>
                    <th className="p-4">Priority</th>
                    <th className="p-4">System Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-700">
                  {schedule.map((task, index) => (
                    <tr key={index} className="hover:bg-slate-700/50 transition">
                      <td className="p-4 font-mono text-blue-400">{task.time}</td>
                      <td className="p-4 font-medium">{task.location}</td>
                      <td className="p-4 text-slate-300">{task.type}</td>
                      <td className="p-4">
                        <span className={`px-3 py-1 rounded-full text-xs font-bold ${
                          task.priority === 'Critical' ? 'bg-red-500/20 text-red-400 border border-red-500/30' :
                          task.priority === 'High' ? 'bg-orange-500/20 text-orange-400 border border-orange-500/30' :
                          'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30'
                        }`}>
                          {task.priority}
                        </span>
                      </td>
                      <td className="p-4">
                        <div className="flex items-center gap-2">
                          <CheckCircle className={`w-4 h-4 ${task.status === 'Piggybacked' ? 'text-purple-400' : 'text-green-400'}`} />
                          <span className={task.status === 'Piggybacked' ? 'text-purple-400 font-bold' : 'text-slate-300'}>
                            {task.status}
                          </span>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        ) : (
          /* GIS MAP VIEW */
          <div className="bg-slate-800 p-2 rounded-xl border border-slate-700 shadow-lg w-full h-[600px] z-0 relative">
            <MapContainer center={[28.6139, 77.2090]} zoom={11} style={{ height: '100%', width: '100%', borderRadius: '8px' }}>
              <TileLayer
  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
  attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
/>
              {/* Fake Active Maintenance Zones for the Prototype */}
              <CircleMarker center={[28.6139, 77.2090]} radius={20} color="red" fillColor="red" fillOpacity={0.4}>
                <Popup className="text-slate-900 font-bold">Critical OHE Wire Maintenance<br/>Sector 9 - Beta</Popup>
              </CircleMarker>
              
              <CircleMarker center={[28.55, 77.10]} radius={15} color="orange" fillColor="orange" fillOpacity={0.4}>
                <Popup className="text-slate-900 font-bold">Track & Signal Piggyback<br/>Sector 4 - Alpha</Popup>
              </CircleMarker>
              
              <CircleMarker center={[28.70, 77.30]} radius={15} color="blue" fillColor="blue" fillOpacity={0.4}>
                <Popup className="text-slate-900 font-bold">Routine Track Inspection<br/>Sector 12 - Delta</Popup>
              </CircleMarker>
            </MapContainer>
          </div>
        )}
      </div>
    </div>
  );
};

export default Dashboard;