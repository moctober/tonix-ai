import { useState, useEffect } from "react";
import "@/App.css";
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Full list of 34 emotions
const emotions = [
  { name: "happy", emoji: "😄" },
  { name: "sad", emoji: "😢" },
  { name: "angry", emoji: "😡" },
  { name: "fear", emoji: "😨" },
  { name: "surprise", emoji: "😲" },
  { name: "disgust", emoji: "🤢" },
  { name: "love", emoji: "❤️" },
  { name: "excited", emoji: "🤩" },
  { name: "proud", emoji: "😌" },
  { name: "grateful", emoji: "🙏" },
  { name: "hopeful", emoji: "🌈" },
  { name: "calm", emoji: "😌" },
  { name: "relieved", emoji: "😮‍💨" },
  { name: "lonely", emoji: "😔" },
  { name: "anxious", emoji: "😰" },
  { name: "frustrated", emoji: "😤" },
  { name: "guilty", emoji: "😓" },
  { name: "jealous", emoji: "😒" },
  { name: "disappointed", emoji: "😞" },
  { name: "embarrassed", emoji: "😳" },
  { name: "tired", emoji: "😴" },
  { name: "confused", emoji: "😕" },
  { name: "curious", emoji: "🤔" },
  { name: "shocked", emoji: "😱" },
  { name: "overwhelmed", emoji: "😵" },
  { name: "nostalgic", emoji: "🥹" },
  { name: "skeptical", emoji: "🤨" },
  { name: "awkward", emoji: "😬" },
  { name: "mischievous", emoji: "😏" },
  { name: "evil", emoji: "😈" },
  { name: "silly", emoji: "🤪" },
  { name: "sarcastic", emoji: "🙃" },
  { name: "bored", emoji: "😐" },
  { name: "cool", emoji: "😎" }
];

function App() {
  const [inputText, setInputText] = useState("");
  const [selectedEmotion, setSelectedEmotion] = useState(null);
  const [showEmotionMenu, setShowEmotionMenu] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [audioPlaying, setAudioPlaying] = useState(false);

  const selectEmotion = (emotion) => {
    setSelectedEmotion(emotion);
    setShowEmotionMenu(false);
  };

  const enhanceDialogue = async () => {
    if (!inputText.trim()) {
      alert("Please enter some dialogue text!");
      return;
    }
    if (!selectedEmotion) {
      alert("Please select an emotion first!");
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await axios.post(`${API}/enhance`, {
        text: inputText,
        emotion: selectedEmotion.name
      });

      setResult({
        enhanced: response.data.enhanced_dialogue,
        emotion: selectedEmotion,
        success: response.data.success,
        error: response.data.error,
        audioBase64: response.data.audio_base64
      });
      
      // Auto-play audio if available
      if (response.data.audio_base64) {
        setTimeout(() => playAudio(response.data.audio_base64), 500);
      }
    } catch (e) {
      console.error("Enhancement error:", e);
      setError(
        e.response?.data?.detail || 
        "Failed to enhance dialogue. Please check if backend is running."
      );
    } finally {
      setLoading(false);
    }
  };

  const playAudio = (audioBase64) => {
    if (!audioBase64) return;
    
    setAudioPlaying(true);
    const audio = new Audio(`data:audio/mp3;base64,${audioBase64}`);
    audio.onended = () => setAudioPlaying(false);
    audio.onerror = () => {
      setAudioPlaying(false);
      console.error("Audio playback failed");
    };
    audio.play().catch(e => {
      setAudioPlaying(false);
      console.error("Audio play error:", e);
    });
  };

  const resetForm = () => {
    setInputText("");
    setResult(null);
    setError(null);
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      enhanceDialogue();
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-zinc-950 via-purple-950 to-zinc-950 text-white flex items-center justify-center p-4 font-sans">
      <div className="max-w-3xl w-full mx-auto">
        
        {/* Header */}
        <div className="text-center mb-12 animate-fade-in">
          <h1 className="text-6xl md:text-7xl font-bold tracking-tighter flex items-center justify-center gap-3 mb-2">
            Tonix AI 
            <span className="text-5xl animate-pulse">✨</span>
          </h1>
          <p className="text-purple-400 text-xl mt-2">
            AI-Powered Cartoon Emotion Enhancer
          </p>
          <p className="text-zinc-500 text-sm mt-1">
            Powered by Gemini 3 Flash
          </p>
        </div>

        {/* Main Input Card */}
        <div className="bg-zinc-900/80 backdrop-blur-lg rounded-3xl p-6 md:p-8 shadow-2xl border border-zinc-800 mb-6">
          
          {/* Textarea */}
          <textarea 
            data-testid="input-dialogue"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            onKeyPress={handleKeyPress}
            className="w-full h-40 bg-zinc-800/50 border border-zinc-700 rounded-2xl p-6 text-lg resize-y focus:outline-none focus:border-purple-500 placeholder-zinc-500 transition-all"
            placeholder="Enter your plain dialogue here... (e.g., 'I am fine')"
          />

          {/* Emotion Selector & Enhance Button */}
          <div className="mt-6 flex flex-col md:flex-row items-stretch md:items-center gap-4">
            <div className="relative flex-shrink-0">
              <button 
                data-testid="emotion-selector"
                onClick={() => setShowEmotionMenu(!showEmotionMenu)}
                className="flex items-center gap-3 bg-zinc-800/50 hover:bg-zinc-700 border border-zinc-700 px-6 py-4 rounded-2xl transition-all w-full md:w-auto"
              >
                <span className="text-3xl">
                  {selectedEmotion ? selectedEmotion.emoji : "🎭"}
                </span>
                <span className="font-medium capitalize">
                  {selectedEmotion ? selectedEmotion.name : "Select Emotion"}
                </span>
                <span className="text-xs text-zinc-500">
                  {showEmotionMenu ? "▲" : "▼"}
                </span>
              </button>

              {/* Emotion Dropdown */}
              {showEmotionMenu && (
                <div className="absolute z-50 mt-2 bg-zinc-900 border border-zinc-700 rounded-2xl p-4 grid grid-cols-6 gap-2 max-h-96 overflow-y-auto shadow-2xl w-full md:w-[500px]">
                  {emotions.map((emotion) => (
                    <button
                      key={emotion.name}
                      data-testid={`emotion-${emotion.name}`}
                      onClick={() => selectEmotion(emotion)}
                      className="flex flex-col items-center justify-center p-3 rounded-xl bg-zinc-800 hover:bg-purple-600 cursor-pointer transition-all transform hover:scale-105"
                    >
                      <span className="text-3xl mb-1">{emotion.emoji}</span>
                      <span className="text-[10px] font-medium capitalize text-center">
                        {emotion.name}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Enhance Button */}
            <button 
              data-testid="enhance-button"
              onClick={enhanceDialogue}
              disabled={loading}
              className="flex-1 bg-gradient-to-r from-purple-600 to-cyan-500 hover:from-purple-700 hover:to-cyan-600 disabled:from-zinc-700 disabled:to-zinc-600 font-bold text-xl py-4 rounded-2xl transition-all flex items-center justify-center gap-3 transform hover:scale-[1.02] active:scale-[0.98]"
            >
              {loading ? (
                <>
                  <div className="w-5 h-5 border-4 border-white border-t-transparent rounded-full animate-spin"></div>
                  <span>Enhancing...</span>
                </>
              ) : (
                <>
                  <span>Enhance Dialogue</span>
                  <span className="text-2xl">✨</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Error Message */}
        {error && (
          <div className="bg-red-900/50 border border-red-700 rounded-2xl p-6 mb-6 animate-slide-in" data-testid="error-message">
            <div className="flex items-start gap-3">
              <span className="text-3xl">⚠️</span>
              <div>
                <p className="font-bold text-lg mb-1">Error</p>
                <p className="text-red-200">{error}</p>
              </div>
            </div>
          </div>
        )}

        {/* Result Section */}
        {result && (
          <div className="bg-zinc-900/80 backdrop-blur-lg rounded-3xl p-6 md:p-8 border border-zinc-800 animate-slide-in" data-testid="result-section">
            <div className="flex items-center gap-4 mb-6">
              <span className="text-5xl">{result.emotion.emoji}</span>
              <div>
                <span className="text-3xl font-bold capitalize">{result.emotion.name}</span>
                {!result.success && (
                  <p className="text-yellow-400 text-sm mt-1">
                    ⚠️ Using fallback enhancement
                  </p>
                )}
              </div>
            </div>
            
            <div className="bg-gradient-to-br from-zinc-800/50 to-purple-900/20 rounded-2xl p-6 mb-6">
              <p className="text-zinc-400 text-sm mb-2 font-bold">Original:</p>
              <p className="text-lg mb-4 text-zinc-300">{inputText}</p>
              
              <div className="border-t border-zinc-700 my-4"></div>
              
              <p className="text-purple-400 text-sm mb-2 font-bold">Enhanced:</p>
              <p className="text-xl leading-relaxed font-medium" data-testid="enhanced-text">
                {result.enhanced}
              </p>
            </div>

            <div className="flex gap-4">
              {result.audioBase64 && (
                <button 
                  data-testid="play-voice-button"
                  onClick={() => playAudio(result.audioBase64)}
                  disabled={audioPlaying}
                  className="flex-1 bg-gradient-to-r from-green-600 to-emerald-500 hover:from-green-700 hover:to-emerald-600 disabled:from-zinc-700 disabled:to-zinc-600 py-4 rounded-2xl font-medium transition-all transform hover:scale-[1.02] flex items-center justify-center gap-2"
                >
                  {audioPlaying ? (
                    <>
                      <span className="animate-pulse">🔊</span>
                      <span>Playing...</span>
                    </>
                  ) : (
                    <>
                      <span>🔊</span>
                      <span>Play Voice</span>
                    </>
                  )}
                </button>
              )}
              
              <button 
                data-testid="try-another-button"
                onClick={resetForm}
                className="flex-1 bg-purple-600 hover:bg-purple-700 py-4 rounded-2xl font-medium transition-all transform hover:scale-[1.02]"
              >
                ✨ Try Another Line
              </button>
            </div>
          </div>
        )}

        {/* Footer */}
        <div className="text-center mt-8 text-zinc-600 text-sm">
          <p>Built for hackathon • Powered by Emergent AI</p>
        </div>
      </div>
    </div>
  );
}

export default App;
