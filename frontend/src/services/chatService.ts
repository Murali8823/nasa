import axios from 'axios';
import { GeminiChatRequest, GeminiChatResponse, WeatherData, ChatMessage } from '../types';

class ChatService {
  private baseURL: string;

  constructor(baseURL: string = '/api') {
    this.baseURL = baseURL;
  }

  async sendMessage(
    query: string,
    weatherContext?: WeatherData,
    conversationHistory?: ChatMessage[]
  ): Promise<GeminiChatResponse> {
    try {
      const request: GeminiChatRequest = {
        query,
        context: weatherContext,
        conversationHistory: conversationHistory?.map(msg => ({
          role: msg.sender === 'user' ? 'user' : 'assistant',
          content: msg.content
        }))
      };

      const response = await axios.post<GeminiChatResponse>(
        `${this.baseURL}/gemini-chat`,
        request,
        {
          headers: {
            'Content-Type': 'application/json',
          },
          timeout: 30000, // 30 second timeout
        }
      );

      return response.data;
    } catch (error) {
      console.error('Chat service error:', error);
      
      if (axios.isAxiosError(error)) {
        if (error.response?.status === 429) {
          throw new Error('Too many requests. Please wait a moment before trying again.');
        } else if (error.response?.status === 500) {
          throw new Error('AI service is temporarily unavailable. Please try again later.');
        } else if (error.code === 'ECONNABORTED') {
          throw new Error('Request timed out. Please try again with a shorter message.');
        }
      }
      
      throw new Error('Failed to get AI response. Please check your connection and try again.');
    }
  }

  async getWeatherExplanation(weatherData: WeatherData, location: string): Promise<GeminiChatResponse> {
    const query = `Can you analyze this weather data for ${location} and provide insights about the conditions, trends, and any notable patterns or risks?`;
    return this.sendMessage(query, weatherData);
  }

  async explainProbabilities(weatherData: WeatherData): Promise<GeminiChatResponse> {
    const query = `Can you explain what these weather probability metrics mean and how they might affect daily activities or planning?`;
    return this.sendMessage(query, weatherData);
  }

  async getWeatherRecommendations(weatherData: WeatherData, activity?: string): Promise<GeminiChatResponse> {
    const baseQuery = `Based on this weather data, what recommendations do you have`;
    const query = activity 
      ? `${baseQuery} for ${activity}?`
      : `${baseQuery} for outdoor activities and daily planning?`;
    return this.sendMessage(query, weatherData);
  }
}

// Create a singleton instance
export const chatService = new ChatService();

// Export the class for testing
export default ChatService;