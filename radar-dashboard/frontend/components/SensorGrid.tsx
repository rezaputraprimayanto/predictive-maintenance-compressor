import SensorLineChart from "./SensorLineChart";
import type { SensorGraphData } from "@/types";

interface SensorGridProps {
  sensors: SensorGraphData[];
}

export default function SensorGrid({ sensors }: SensorGridProps) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      {sensors.map((sensor) => (
        <SensorLineChart
          key={sensor.sensor_name}
          title={sensor.sensor_name}
          data={sensor.data}
        />
      ))}
    </div>
  );
}
