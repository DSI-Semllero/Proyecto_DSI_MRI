import VolumeViewer from "./MRIViewer";
import DemoApiViewer from "./DemoApiViewer";

function App() {
  // Si la URL tiene /demo, mostrar el demo que consume la API real
  // Si no, mostrar el visor original de Jhan sin cambios
  const isDemo = window.location.pathname === "/demo";

  if (isDemo) {
    return <DemoApiViewer />;
  }

  return (
    <VolumeViewer url="https://niivue.github.io/niivue-demo-images/mni152.nii.gz" />
  );
}

export default App;
