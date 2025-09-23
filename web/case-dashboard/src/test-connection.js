// Quick connection test - run in browser console
async function testConnection() {
  console.log('Testing API connection...');
  
  try {
    // Test API Gateway health
    const healthResponse = await fetch('http://localhost:8000/health');
    const healthData = await healthResponse.json();
    console.log('✅ API Gateway Health:', healthData);
    
    // Test cases endpoint
    const casesResponse = await fetch('http://localhost:8000/api/v1/cases', {
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${localStorage.getItem('legal-sim-token') || 'test-token'}`
      }
    });
    
    if (casesResponse.ok) {
      const casesData = await casesResponse.json();
      console.log('✅ Cases API:', casesData);
    } else {
      console.log('❌ Cases API Error:', casesResponse.status, await casesResponse.text());
    }
    
  } catch (error) {
    console.log('❌ Connection Error:', error);
  }
}

// Run the test
testConnection();
