import '@mantine/core/styles.css';

import { AppShell, MantineProvider, Space, Stack, Switch, Title } from '@mantine/core';
import { useCallback, useEffect, useState } from 'react';

type DeviceState = { is_on: boolean }
type DeviceType = { name: string, alias: string, state: DeviceState }
type DeviceGroup = { name: string, is_default: boolean, devices: DeviceType[]}
type HouseDevices = { house_name: string, device_groups: DeviceGroup[]}

function useDataFetch(url: string) {
  const [devices, setDevices] = useState<HouseDevices|null>(null);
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
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [url]);

  const handleDeviceToggle = async (groupIdx: number, deviceIdx: number, newState: boolean) => {    
    let device = devices!.device_groups[groupIdx].devices[deviceIdx]
    let newDeviceState: DeviceState = {
        "is_on": newState
      }
    const response = await fetch(`/home-auto/api/devices/${device.name}/state`, {
      method: 'PUT', // Specify the PUT method
      headers: {
        'Content-Type': 'application/json', // Set the content type
      },
      body: JSON.stringify(newDeviceState) // Send the data as a JSON string
    });
    if (response.ok) {
      const updatedDevices = {
        house_name: devices!.house_name,
        device_groups: devices!.device_groups,
      }
      updatedDevices.device_groups=devices!.device_groups.map((group, i) => {
        if (i == groupIdx) {
          group.devices[deviceIdx].state = newDeviceState
        }
        return group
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

function DeviceGroup({children, group}: { children: React.ReactNode, group: DeviceGroup }) {
  return (
    <div>
      <Title order={2}>{group.name}</Title>
      <Space h="sm" />
      <Stack pl="sm">
        {children}
      </Stack>
    </div>
  )
}

function Device({device, groupIdx, deviceIdx, onChange}: { device: DeviceType, groupIdx: number, deviceIdx: number, onChange: (groupIdx: number, deviceIdx: number, currentState: boolean)=>void }) {
  return <Switch size="lg" checked={device.state.is_on} label={device.alias} onChange={(event) => onChange(groupIdx, deviceIdx, event.currentTarget.checked)}/>
}

export default function App() {
  const { devices, handleDeviceToggle } = useDataFetch('/home-auto/api/devices');

  useEffect(() => {
    document.title = devices?.house_name || "home-auto"
  }, [devices])

  return <MantineProvider defaultColorScheme="auto">
    <AppShell padding="md" header={{height:48}}>
      <AppShell.Header>
        <Title>{devices?.house_name} Devices</Title>
      </AppShell.Header>
      <AppShell.Main>
        <Stack>
        {devices?.device_groups.map((group, i) => <DeviceGroup key={group.name} group={group}>
            {group.devices.map((device, j) => <Device key={device.name} device={device} groupIdx={i} deviceIdx={j} onChange={handleDeviceToggle}/>)}
          </DeviceGroup>
          )}
        </Stack>
      </AppShell.Main>
    </AppShell>
  </MantineProvider>;
}