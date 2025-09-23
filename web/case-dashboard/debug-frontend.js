#!/usr/bin/env node

const { execSync } = require('child_process');
const fs = require('fs');
const path = require('path');

console.log('🔍 Frontend Debugging Script\n');

// Check if we're in the right directory
if (!fs.existsSync('package.json')) {
  console.log('❌ Not in frontend directory. Run from web/case-dashboard/');
  process.exit(1);
}

// 1. Check Node.js version
console.log('1. Checking Node.js version...');
try {
  const nodeVersion = execSync('node --version', { encoding: 'utf8' }).trim();
  console.log(`✅ Node.js: ${nodeVersion}`);
} catch (error) {
  console.log('❌ Node.js not found');
}

// 2. Check npm version
console.log('\n2. Checking npm version...');
try {
  const npmVersion = execSync('npm --version', { encoding: 'utf8' }).trim();
  console.log(`✅ npm: ${npmVersion}`);
} catch (error) {
  console.log('❌ npm not found');
}

// 3. Check dependencies
console.log('\n3. Checking dependencies...');
if (fs.existsSync('node_modules')) {
  console.log('✅ node_modules exists');
} else {
  console.log('❌ node_modules missing. Run: npm install');
}

// 4. Check environment variables
console.log('\n4. Checking environment variables...');
const envFile = '.env';
if (fs.existsSync(envFile)) {
  console.log('✅ .env file exists');
  const envContent = fs.readFileSync(envFile, 'utf8');
  if (envContent.includes('REACT_APP_API_URL')) {
    console.log('✅ REACT_APP_API_URL is set');
  } else {
    console.log('❌ REACT_APP_API_URL not found in .env');
  }
} else {
  console.log('❌ .env file missing');
}

// 5. Check backend connectivity
console.log('\n5. Testing backend connectivity...');
const http = require('http');

function testEndpoint(port, path, name) {
  return new Promise((resolve) => {
    const req = http.get(`http://localhost:${port}${path}`, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const json = JSON.parse(data);
          console.log(`✅ ${name}: ${json.status || 'OK'}`);
          resolve(true);
        } catch (e) {
          console.log(`❌ ${name}: Invalid JSON response`);
          resolve(false);
        }
      });
    });
    
    req.on('error', () => {
      console.log(`❌ ${name}: Connection failed`);
      resolve(false);
    });
    
    req.setTimeout(5000, () => {
      console.log(`❌ ${name}: Timeout`);
      req.destroy();
      resolve(false);
    });
  });
}

async function testBackend() {
  await testEndpoint(8000, '/health', 'API Gateway');
  await testEndpoint(8001, '/health', 'Evidence Service');
  await testEndpoint(8002, '/health', 'Storyboard Service');
}

testBackend().then(() => {
  console.log('\n6. Next steps:');
  console.log('   - If backend services are down: make up');
  console.log('   - If dependencies missing: npm install');
  console.log('   - If .env missing: copy from .env.example');
  console.log('   - Start frontend: npm start');
  console.log('   - Open browser: http://localhost:3002');
});
