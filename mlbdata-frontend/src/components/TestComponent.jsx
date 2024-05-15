import React, { useEffect } from 'react';

function TestComponent() {
  useEffect(() => {
    console.log('Component mounted');
  }, []);
  return <div>Test Component</div>;
}

export default TestComponent;