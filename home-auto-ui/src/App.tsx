import '@mantine/core/styles.css';

import { AppShell, MantineProvider, Space, Stack, Switch, Title } from '@mantine/core';
import { useCallback, useEffect, useState } from 'react';

type DeviceState = { is_on: boolean }
type DeviceType = { name: string, alias: string, state: DeviceState }

function useDataFetch(url: string) {
  const [devices, setDevices] = useState<DeviceType[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Define the fetch logic using useCallback to maintain reference stability
  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(url);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const result = await response.json();
      setDevices(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [url]);

  const handleDeviceToggle = async (index: number, newState: boolean) => {
    console.log(`Changing ${index} to state ${newState}`)
    let device = devices[index] 
    let newDeviceState: DeviceState = {
        "is_on": newState
      }
    const response = await fetch(`/api/devices/${device.name}/state`, {
      method: 'PUT', // Specify the PUT method
      headers: {
        'Content-Type': 'application/json', // Set the content type
      },
      body: JSON.stringify(newDeviceState) // Send the data as a JSON string
    });
    if (response.ok) {
      const updatedDevices = devices.map((device, i) => {
        if (i == index) {
          device.state = newDeviceState
        }
        return device
      })
      
      setDevices(updatedDevices)
    }
  }

  // Fetch on page load
  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Return data, loading state, error, and the manual fetch function
  return { devices, loading, error, fetchData, handleDeviceToggle };
}

function Device({device, index, onChange}: { device: DeviceType, index: number, onChange: (index: number, currentState: boolean)=>void }) {
  return <Switch size="xl" checked={device.state.is_on} label={device.alias} onChange={(event) => onChange(index, event.currentTarget.checked)}/>
}

export default function App() {
  const { devices, loading, error, fetchData, handleDeviceToggle } = useDataFetch('/api/devices');



  return <MantineProvider>
    <AppShell padding="md" header={{height:48}}>
      <AppShell.Header>
        <Title>Kaasa House Devices</Title>
      </AppShell.Header>
      <AppShell.Main>
        <Stack>
          {devices.map((device, i) => <Device key={device.name} device={device} index={i} onChange={handleDeviceToggle}/>)}
        </Stack>
      </AppShell.Main>
    </AppShell>
  </MantineProvider>;
}