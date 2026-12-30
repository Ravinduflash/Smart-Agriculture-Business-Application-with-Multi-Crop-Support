// Smart Agriculture App Knowledge Base
// This contains all the specific information about your app's features, navigation, and functionality

export interface KnowledgeItem {
  id: string;
  category: string;
  question: string;
  answer: string;
  keywords: string[];
  relatedTopics: string[];
  difficulty: 'beginner' | 'intermediate' | 'advanced';
}

export const APP_KNOWLEDGE_BASE: KnowledgeItem[] = [
  // NAVIGATION & BASIC USAGE
  {
    id: 'nav-001',
    category: 'navigation',
    question: 'How do I navigate through the app?',
    answer: 'Use the sidebar menu on the left to navigate between different sections:\n• Dashboard - Overview of your farm data\n• Crop Management - Manage your crops\n• IoT Sensors - Monitor sensor readings\n• Analytics & Reports - View detailed analytics\n• ML Models - Access machine learning features\n• Notifications - Check alerts and updates\n• Settings - Configure app preferences\n\nClick any menu item to instantly switch between sections.',
    keywords: ['navigation', 'menu', 'sidebar', 'sections', 'navigate'],
    relatedTopics: ['dashboard', 'crop-management', 'sensors'],
    difficulty: 'beginner'
  },
  
  // CROP MANAGEMENT
  {
    id: 'crop-001',
    category: 'crop-management',
    question: 'How do I add a new crop to the system?',
    answer: 'To add a new crop:\n1. Go to "Crop Management" from the sidebar menu\n2. Click the "Add New Crop" button\n3. Fill in the crop details:\n   • Crop name and type\n   • Planting date\n   • Expected harvest date\n   • Field location\n   • Soil requirements\n4. Click "Save Crop" to add it to your system\n\nYour new crop will appear in the crop list and you can track its progress through growth stages.',
    keywords: ['add crop', 'new crop', 'crop management', 'planting', 'create crop'],
    relatedTopics: ['crop-tracking', 'harvest-planning', 'soil-management'],
    difficulty: 'beginner'
  },
  
  {
    id: 'crop-002',
    category: 'crop-management',
    question: 'How do I track crop growth stages?',
    answer: 'Track crop growth stages in the Crop Management section:\n1. Select your crop from the crop list\n2. View the growth timeline showing:\n   • Germination stage\n   • Vegetative growth\n   • Flowering stage\n   • Fruit development\n   • Harvest readiness\n3. Update growth stage manually or let the system auto-detect based on sensor data\n4. Set alerts for important growth milestones\n\nThe system uses your IoT sensor data to automatically update growth stages when possible.',
    keywords: ['crop growth', 'growth stages', 'timeline', 'tracking', 'stages'],
    relatedTopics: ['sensors', 'alerts', 'harvest-planning'],
    difficulty: 'intermediate'
  },

  {
    id: 'crop-003',
    category: 'crop-management',
    question: 'How do I get crop recommendations for my farm?',
    answer: 'Use the rule-based crop advice on the ML Models page:\n1. Go to "ML Models"\n2. Find "Agronomic Decision Support (knowledge-based)"\n3. Choose a crop and, if you want a harvest estimate, a planting date\n4. Click "Run Advisory"\n\nYou get:\n• A suitability score for each crop, with the reasons\n• The recommended planting months\n• An estimated harvest window\n\nThe advice comes from fixed rules based on published farming guides and your sensor history. It is not a trained model, and the score is not a measure of accuracy.',
    keywords: ['crop recommendations', 'crop selection', 'rule-based advice', 'farm planning'],
    relatedTopics: ['ai-recommendations', 'crop-planning', 'farm-optimization'],
    difficulty: 'intermediate'
  },

  {
    id: 'crop-004',
    category: 'crop-management',
    question: 'How do I plan crop rotation?',
    answer: 'The app does not plan crop rotation for you. These general tips can help:\n\n• Rotate crop families (legumes → grains → vegetables)\n• Consider what each crop takes from the soil and gives back\n• Break pest and disease cycles by not repeating the same crop family\n• Balance crops that need many inputs with crops that need few\n• Keep a record of what you grew, and when\n\nYou can check whether a crop suits your field with "Run Advisory" on the ML Models page. That advice comes from fixed rules based on published farming guides.',
    keywords: ['crop rotation', 'rotation planning', 'soil health', 'pest management', 'nutrient management'],
    relatedTopics: ['soil-management', 'pest-control', 'farm-optimization'],
    difficulty: 'advanced'
  },
  
  // IOT SENSORS
  {
    id: 'sensor-001',
    category: 'sensors',
    question: 'How do I monitor soil moisture levels?',
    answer: 'Monitor soil moisture in the IoT Sensors section:\n1. Go to "IoT Sensors" from the sidebar\n2. Find the "Soil Moisture" sensor card\n3. View current readings:\n   • Percentage of soil moisture\n   • Status (Dry, Optimal, Wet)\n   • Trend over time\n4. Click on the sensor for detailed historical data\n5. Set up alerts for low/high moisture levels\n\nThe system updates readings every 20 seconds and provides irrigation recommendations based on your crop needs.',
    keywords: ['soil moisture', 'sensors', 'irrigation', 'moisture levels', 'monitoring'],
    relatedTopics: ['irrigation', 'crop-health', 'alerts'],
    difficulty: 'beginner'
  },
  
  {
    id: 'sensor-002',
    category: 'sensors',
    question: 'How do I check temperature and humidity readings?',
    answer: 'Check environmental conditions in IoT Sensors:\n1. Navigate to "IoT Sensors" section\n2. View the Temperature and Humidity cards showing:\n   • Current temperature in °C/°F\n   • Current humidity percentage\n   • Status indicators (Normal, High, Low)\n   • 24-hour trend graphs\n3. Click on any sensor card for detailed analysis\n4. Set up automated alerts for extreme conditions\n\nThe system monitors optimal ranges for your specific crops and provides recommendations.',
    keywords: ['temperature', 'humidity', 'environmental', 'monitoring', 'weather'],
    relatedTopics: ['crop-health', 'alerts', 'climate-control'],
    difficulty: 'beginner'
  },
  
  {
    id: 'sensor-003',
    category: 'sensors',
    question: 'How do I set up sensor alerts and notifications?',
    answer: 'Set up sensor alerts:\n1. Go to IoT Sensors section\n2. Click on any sensor card\n3. Click "Alert Settings" button\n4. Configure thresholds:\n   • Minimum and maximum values\n   • Alert frequency\n   • Notification methods (email, app, SMS)\n5. Save your alert preferences\n\nYou can also manage all alerts from the Notifications section in the sidebar.',
    keywords: ['alerts', 'notifications', 'thresholds', 'monitoring', 'warnings'],
    relatedTopics: ['notifications', 'monitoring', 'automation'],
    difficulty: 'intermediate'
  },
  
  // DASHBOARD
  {
    id: 'dash-001',
    category: 'dashboard',
    question: 'What information is shown on the dashboard?',
    answer: 'The Dashboard provides an overview of your farm:\n• Sensor readings (soil moisture, temperature, humidity and others)\n• Temperature forecast for the next hours\n• Sensor health check for possible faults\n• Soil quality overview\n• Farming advice written by Google Gemini (not evaluated)\n\nThe app has no yield prediction, and the dashboard does not detect diseases.',
    keywords: ['dashboard', 'overview', 'farm status', 'summary', 'monitoring'],
    relatedTopics: ['sensors', 'crops', 'analytics'],
    difficulty: 'beginner'
  },
  
  {
    id: 'dash-002',
    category: 'dashboard',
    question: 'Does the app predict my yield?',
    answer: 'The app does not predict yield. We had too few real harvests to train and test a yield model, so none is used.\n\nWhat you can see instead:\n• Analytics & Reports: the yield you recorded for each harvest cycle\n• ML Models → "Run Advisory": an estimated harvest window from fixed rules based on published farming guides',
    keywords: ['yield prediction', 'harvest', 'charts', 'analytics'],
    relatedTopics: ['analytics', 'machine-learning', 'harvest-planning'],
    difficulty: 'intermediate'
  },

  {
    id: 'dash-003',
    category: 'dashboard',
    question: 'Where can I see crop recommendations on the dashboard?',
    answer: 'Crop recommendations are not on the dashboard. Go to "ML Models" and click "Run Advisory" under "Agronomic Decision Support (knowledge-based)".\n\nThe advice comes from fixed rules based on published farming guides and your sensor history. It is not a trained model.',
    keywords: ['dashboard recommendations', 'crop suggestions', 'recommendation widgets', 'quick access'],
    relatedTopics: ['ml-models', 'crop-recommendations', 'dashboard-navigation'],
    difficulty: 'beginner'
  },
  
  // ANALYTICS & REPORTS
  {
    id: 'analytics-001',
    category: 'analytics',
    question: 'How do I generate farm performance reports?',
    answer: 'Generate reports in Analytics & Reports:\n1. Go to "Analytics & Reports" from sidebar\n2. Select report type:\n   • Crop performance\n   • Sensor data analysis\n   • Yield tracking\n   • Resource usage\n3. Choose time period (daily, weekly, monthly, yearly)\n4. Select specific crops or fields\n5. Click "Generate Report"\n6. Export as PDF or Excel for sharing\n\nReports include charts, trends, and actionable insights.',
    keywords: ['reports', 'analytics', 'performance', 'data analysis', 'export'],
    relatedTopics: ['data-export', 'performance-tracking', 'insights'],
    difficulty: 'intermediate'
  },
  
  {
    id: 'analytics-002',
    category: 'analytics',
    question: 'How do I analyze historical sensor data?',
    answer: 'Analyze historical data:\n1. Navigate to Analytics & Reports\n2. Select "Historical Data Analysis"\n3. Choose sensors to analyze:\n   • Soil moisture trends\n   • Temperature patterns\n   • Humidity variations\n   • NPK levels over time\n4. Set date range for analysis\n5. View interactive charts with:\n   • Trend lines\n   • Seasonal patterns\n   • Anomaly detection\n   • Correlation analysis\n\nUse this data to optimize irrigation schedules and crop management.',
    keywords: ['historical data', 'trends', 'analysis', 'patterns', 'optimization'],
    relatedTopics: ['sensors', 'optimization', 'data-insights'],
    difficulty: 'advanced'
  },
  
  // MACHINE LEARNING
  {
    id: 'ml-001',
    category: 'machine-learning',
    question: 'How do I use the machine learning models in the ML Models section?',
    answer: 'The ML Models page has three parts:\n\n**1. On-device models (trained on our field data)**\n• Click "Run On-Device Models"\n• One set of models forecasts temperature and humidity for 1, 6 and 24 hours ahead\n• Another model checks the newest sensor reading for faults\n• Google Gemini then explains the results in simple words. It does not make the forecasts.\n\n**2. Agronomic decision support (fixed rules)**\n• Click "Run Advisory" for crop suitability, planting months and a harvest window\n• The rules come from published farming guides. This is not a trained model.\n\n**3. Plant disease check (Google Gemini)**\n• Upload a photo and Gemini suggests a likely disease and treatment options\n• We did not train or evaluate this. Ask an agriculture officer before you treat your crop.\n\nThe app does not use a yield prediction model.',
    keywords: ['ML models', 'machine learning', 'temperature forecast', 'humidity forecast', 'sensor faults', 'disease check', 'rule-based advice'],
    relatedTopics: ['ai-recommendations', 'crop-planning', 'disease-management'],
    difficulty: 'intermediate'
  },
  
  {
    id: 'ml-002',
    category: 'machine-learning',
    question: 'How do I run the ML models?',
    answer: 'You cannot train models in the app. The forecasting and fault-check models were trained before, on data from our field tests.\n\n**To run them:**\n1. Go to "ML Models"\n2. Click "Run On-Device Models"\n3. Read the forecast table and the sensor health result\n4. Read the short explanation from Google Gemini below them\n\nThe models need enough recent sensor readings. If there are too few, the page tells you that no forecast is available.',
    keywords: ['run models', 'model results', 'forecast', 'sensor health'],
    relatedTopics: ['ml-models', 'farm-optimization', 'ai-analysis'],
    difficulty: 'intermediate'
  },

  {
    id: 'ml-003',
    category: 'machine-learning',
    question: 'How does the crop advice work?',
    answer: 'The crop advice on the ML Models page does not come from a trained AI model. It uses fixed rules based on published farming guides, together with your sensor history.\n\n1. Go to "ML Models"\n2. Click "Run Advisory"\n3. Compare the suitability scores and read the reasons under each crop\n\nThe score shows how well the conditions match the published ranges. It is not a confidence or accuracy value. The app does not predict yield, prices or profit.',
    keywords: ['crop recommendations', 'crop selection', 'rule-based advice', 'soil analysis', 'crop planning'],
    relatedTopics: ['crop-planning', 'soil-analysis', 'yield-forecasting', 'profitability'],
    difficulty: 'intermediate'
  },

  {
    id: 'ml-004',
    category: 'machine-learning',
    question: 'What is the custom crop recommendation engine?',
    answer: 'The custom crop recommendation engine is an advanced feature currently in development:\n\n**Planned Features:**\n• Personalized recommendations based on your specific farm history\n• Integration with your local agricultural conditions\n• Customizable criteria weighting (yield vs. profitability vs. sustainability)\n• Local market integration for price predictions\n• Seasonal planning with crop rotation optimization\n• Resource requirement analysis (water, fertilizer, labor)\n\n**Current Status:**\n• Feature is under development\n• Will be available in a future update\n• Until then, use the rule-based "Run Advisory" on the ML Models page\n\n**How it will differ from the rule-based advice:**\n• More personalized to your specific farm\n• Customizable recommendation criteria\n• Integration with your historical data\n• Local market and supplier integration\n\nStay tuned for updates on this exciting feature!',
    keywords: ['custom crop recommendations', 'personalized recommendations', 'farm-specific', 'custom engine', 'future feature', 'development'],
    relatedTopics: ['crop-planning', 'farm-optimization', 'ai-recommendations'],
    difficulty: 'advanced'
  },

  {
    id: 'ml-005',
    category: 'machine-learning',
    question: 'What is the difference between the current crop advice and the custom engine?',
    answer: '**Crop advice in the app now:**\n• Uses fixed rules based on published farming guides and your sensor history\n• Shows the reasons for each score\n• Is not a trained model\n\n**Custom recommendation engine:**\n• This is planned, but it is not in the app.',
    keywords: ['crop recommendation comparison', 'rule-based advice', 'custom engine', 'crop selection', 'farm planning'],
    relatedTopics: ['crop-planning', 'ai-recommendations', 'farm-optimization'],
    difficulty: 'intermediate'
  },

  {
    id: 'ml-006',
    category: 'machine-learning',
    question: 'How do I prepare my farm data for the custom crop recommendation engine?',
    answer: 'Prepare your farm data for the upcoming custom recommendation engine:\n\n**Data Collection Steps:**\n1. **Historical Records:**\n   • Document all past crop types and varieties\n   • Record planting and harvest dates\n   • Track yield quantities and quality\n   • Note any issues or challenges\n\n2. **Sensor Data Management:**\n   • Ensure consistent sensor readings\n   • Maintain soil moisture, temperature, and NPK data\n   • Keep weather condition records\n   • Document irrigation and fertilization schedules\n\n3. **Financial Records:**\n   • Track input costs (seeds, fertilizer, labor)\n   • Record selling prices and market conditions\n   • Calculate profitability per crop\n   • Monitor resource usage costs\n\n4. **Farm-Specific Information:**\n   • Soil testing results\n   • Field characteristics and microclimates\n   • Available resources and constraints\n   • Personal farming goals and preferences\n\n**Data Quality Tips:**\n• Use consistent measurement units\n• Regular data backup and validation\n• Document any unusual events or conditions\n• Maintain detailed crop growth stage records\n\nGood data preparation now will enable better personalized recommendations later!',
    keywords: ['data preparation', 'farm data', 'custom recommendations', 'historical records', 'data collection'],
    relatedTopics: ['data-management', 'farm-optimization', 'record-keeping'],
    difficulty: 'advanced'
  },
  
  // NOTIFICATIONS
  {
    id: 'notif-001',
    category: 'notifications',
    question: 'How do I manage alerts and notifications?',
    answer: 'Manage notifications:\n1. Go to "Notifications" from sidebar\n2. View all alerts categorized by:\n   • Critical alerts (immediate attention)\n   • Warnings (should address soon)\n   • Information (FYI updates)\n3. Configure notification preferences:\n   • Email notifications\n   • SMS alerts\n   • In-app notifications\n4. Set quiet hours and frequency limits\n5. Mark notifications as read/unread\n\nYou can also access recent notifications from the header bell icon.',
    keywords: ['notifications', 'alerts', 'messages', 'warnings', 'settings'],
    relatedTopics: ['alerts', 'settings', 'communication'],
    difficulty: 'beginner'
  },
  
  // SETTINGS & CONFIGURATION
  {
    id: 'settings-001',
    category: 'settings',
    question: 'How do I configure my farm profile and preferences?',
    answer: 'Configure your farm settings:\n1. Go to "Settings" from sidebar\n2. Update Farm Profile:\n   • Farm name and location\n   • Farm size and crop types\n   • Contact information\n3. Set Preferences:\n   • Language settings\n   • Units (metric/imperial)\n   • Time zone\n   • Notification preferences\n4. Configure Sensor Settings:\n   • Calibration parameters\n   • Reading intervals\n   • Alert thresholds\n5. Save all changes\n\nProper configuration ensures accurate readings and relevant recommendations.',
    keywords: ['settings', 'configuration', 'profile', 'preferences', 'calibration'],
    relatedTopics: ['setup', 'customization', 'optimization'],
    difficulty: 'beginner'
  },
  
  // TROUBLESHOOTING
  {
    id: 'trouble-001',
    category: 'troubleshooting',
    question: 'Why are my sensor readings showing "N/A" or not updating?',
    answer: 'Sensor reading issues can be caused by:\n1. Check sensor connections:\n   • Ensure sensors are properly connected\n   • Verify power supply\n   • Check for loose wires\n2. Network connectivity:\n   • Confirm WiFi/internet connection\n   • Check signal strength\n3. Sensor calibration:\n   • Go to Settings → Sensor Calibration\n   • Run calibration procedure\n4. Contact support if issues persist\n\nThe system will show "N/A" when sensors are offline or readings are outside normal ranges.',
    keywords: ['sensor issues', 'troubleshooting', 'not updating', 'connection', 'calibration'],
    relatedTopics: ['sensors', 'connectivity', 'maintenance'],
    difficulty: 'intermediate'
  },

  {
    id: 'trouble-002',
    category: 'troubleshooting',
    question: 'Why are my crop recommendations not showing or seem inaccurate?',
    answer: 'Crop advice on the ML Models page can be missing or look wrong for these reasons:\n\n1. **Too few sensor readings:** check that the sensor node is on and sending data\n2. **Wrong sensor values:** look at the sensor health check on the dashboard for a possible fault\n3. **Connection problems:** check your internet connection and reload the page\n4. **Limits of the rules:** the advice uses general published ranges, so your own field can be different\n\nOur soil moisture and NPK sensors were not calibrated in a laboratory. Use their values only as trends.',
    keywords: ['crop recommendations', 'recommendation problems', 'inaccurate suggestions', 'troubleshooting'],
    relatedTopics: ['crop-recommendations', 'farm-profile', 'sensor-calibration'],
    difficulty: 'intermediate'
  },

  {
    id: 'trouble-003',
    category: 'troubleshooting',
    question: 'How accurate is the crop advice, and how can I improve it?',
    answer: 'We have not measured how accurate the crop advice is. It comes from fixed rules based on published farming guides, and it does not learn from your data.\n\nYou can still give it better inputs:\n• Keep the sensors clean and connected\n• Check the sensor health result on the dashboard\n• Enter the correct planting date for the harvest estimate\n• Do a laboratory soil test, because the soil sensors in the app show only trends\n\nBefore big decisions, ask your local agriculture officer.',
    keywords: ['recommendation accuracy', 'data quality', 'soil testing', 'farm profile', 'improvement'],
    relatedTopics: ['data-management', 'soil-analysis', 'farm-optimization'],
    difficulty: 'advanced'
  },

  {
    id: 'ml-006',
    category: 'machine-learning',
    question: 'Can I train ML models in the ML Models section?',
    answer: 'You cannot train models in the ML Models section. There are no training jobs in the app.\n\n• The forecasting and fault-check models were trained before, on data from our five field deployments (23,166 readings in total)\n• After the sensor node moves to a new place, the models need new training data. This is done outside the app.\n• The plant disease check uses Google Gemini, which we did not train\n• The crop, planting and harvest advice uses fixed rules, so it needs no training',
    keywords: ['ML training', 'model training', 'field data', 'ML Models page'],
    relatedTopics: ['ml-models', 'training-procedures', 'model-parameters'],
    difficulty: 'intermediate'
  },

  {
    id: 'ml-007',
    category: 'machine-learning',
    question: 'What models are available in the ML Models section?',
    answer: '**Models trained on our field data**\n• **Forecasts:** temperature and humidity for 1, 6 and 24 hours ahead\n• **Sensor check:** looks for faults in the newest sensor reading\n\n**Not trained by us**\n• **Plant disease check:** Google Gemini looks at your photo. We have not evaluated it, so we cannot say how accurate it is.\n• **Crop, planting and harvest advice:** fixed rules based on published farming guides\n\n**Not in the app**\n• **Yield prediction:** we had too few real harvests to train and test a yield model\n\n**What we measured in our field tests**\n• Temperature, 1 hour ahead: average error 1.53 °C\n• Humidity, 1 hour ahead: average error 3.76 percentage points\n• 6 and 24 hours ahead: no clear gain over "the same as yesterday at this time"\n\nThe models in the app were trained again on the field data, and these copies were not tested again.',
    keywords: ['ML models', 'temperature forecast', 'humidity forecast', 'sensor faults', 'disease check', 'yield prediction', 'model results'],
    relatedTopics: ['ml-models', 'farm-optimization', 'ai-analysis'],
    difficulty: 'intermediate'
  },

  {
    id: 'ml-008',
    category: 'machine-learning',
    question: 'What results do I get from the ML Models page?',
    answer: '**Run On-Device Models** shows:\n• A table with temperature and humidity now and in 1, 6 and 24 hours\n• The sensor health result: normal, or a possible fault and the sensor to check\n• A short explanation from Google Gemini\n\nThe 1-hour forecast is the most useful one. Use the 6-hour and 24-hour values only as a rough guide.\n\n**Run Advisory** shows crop suitability, planting months and a harvest window from fixed rules.\n\n**Analyze Photo** shows a likely plant disease and treatment options from Google Gemini. You can download this report. We have not evaluated these answers, so check them with an agriculture officer.',
    keywords: ['model results', 'forecast table', 'sensor health', 'disease report', 'download reports'],
    relatedTopics: ['ml-models', 'training-procedures', 'farm-optimization'],
    difficulty: 'intermediate'
  },
  
  // ADVANCED FEATURES
  {
    id: 'advanced-001',
    category: 'advanced',
    question: 'How do I set up automated irrigation based on sensor data?',
    answer: 'Set up automated irrigation:\n1. Go to IoT Sensors → Soil Moisture\n2. Click "Automation Settings"\n3. Configure triggers:\n   • Moisture threshold (e.g., below 30%)\n   • Time restrictions (avoid midday)\n   • Weather conditions (don\'t water if rain expected)\n4. Set irrigation parameters:\n   • Duration and intensity\n   • Zones to water\n   • Repeat intervals\n5. Enable automation and monitor\n\nThe system will automatically trigger irrigation when conditions are met.',
    keywords: ['automation', 'irrigation', 'automated watering', 'smart irrigation', 'triggers'],
    relatedTopics: ['sensors', 'automation', 'water-management'],
    difficulty: 'advanced'
  },
  
  // MOBILE ACCESS
  {
    id: 'mobile-001',
    category: 'mobile',
    question: 'How do I access the app on mobile devices?',
    answer: 'Access on mobile:\n1. Open your mobile browser\n2. Navigate to your app URL\n3. The app is fully responsive and works on:\n   • Smartphones (iOS/Android)\n   • Tablets\n   • All screen sizes\n4. For better experience:\n   • Add to home screen for app-like access\n   • Use landscape mode for charts\n   • Enable notifications in browser\n\nAll features are available on mobile with touch-optimized interface.',
    keywords: ['mobile', 'smartphone', 'tablet', 'responsive', 'touch'],
    relatedTopics: ['accessibility', 'user-interface', 'notifications'],
    difficulty: 'beginner'
  }
];

// Categories for organizing knowledge
export const KNOWLEDGE_CATEGORIES = {
  navigation: 'Navigation & Basic Usage',
  'crop-management': 'Crop Management & Planning',
  sensors: 'IoT Sensors & Monitoring',
  dashboard: 'Dashboard & Overview',
  analytics: 'Analytics & Reports',
  'machine-learning': 'AI & Machine Learning',
  notifications: 'Notifications & Alerts',
  settings: 'Settings & Configuration',
  troubleshooting: 'Troubleshooting & Support',
  advanced: 'Advanced Features',
  mobile: 'Mobile Access'
};

// Function to search knowledge base
export const searchKnowledgeBase = (query: string): KnowledgeItem[] => {
  const searchTerms = query.toLowerCase().split(' ');
  
  return APP_KNOWLEDGE_BASE.filter(item => {
    const searchableText = `${item.question} ${item.answer} ${item.keywords.join(' ')}`.toLowerCase();
    return searchTerms.some(term => searchableText.includes(term));
  }).sort((a, b) => {
    // Sort by relevance - count matching terms
    const aMatches = searchTerms.filter(term => 
      `${a.question} ${a.answer} ${a.keywords.join(' ')}`.toLowerCase().includes(term)
    ).length;
    const bMatches = searchTerms.filter(term => 
      `${b.question} ${b.answer} ${b.keywords.join(' ')}`.toLowerCase().includes(term)
    ).length;
    return bMatches - aMatches;
  });
};

// Get related topics
export const getRelatedTopics = (currentItem: KnowledgeItem): KnowledgeItem[] => {
  return APP_KNOWLEDGE_BASE.filter(item => 
    item.id !== currentItem.id && 
    (item.relatedTopics.some(topic => currentItem.relatedTopics.includes(topic)) ||
     item.category === currentItem.category)
  ).slice(0, 3);
};
