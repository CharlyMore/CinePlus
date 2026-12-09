window.formatearHoraCine = function (hora) {
  const [horas, minutos] = hora.split(':').map(Number);
  const periodo = horas < 12 ? 'AM' : 'PM';
  const hora12 = horas % 12 || 12;

  return `${String(hora12).padStart(2, '0')}:${String(minutos).padStart(2, '0')} ${periodo}`;
};

window.convertirHoraCineA24 = function (hora, periodo) {
  const [hora12, minutos] = hora.split(':').map(Number);
  const horas = (hora12 % 12) + (periodo === 'PM' ? 12 : 0);

  return `${String(horas).padStart(2, '0')}:${String(minutos).padStart(2, '0')}`;
};

window.separarHoraCine = function (hora) {
  const [horas, minutos] = hora.split(':').map(Number);
  const periodo = horas < 12 ? 'AM' : 'PM';
  const hora12 = horas % 12 || 12;

  return {
    hora: `${String(hora12).padStart(2, '0')}:${String(minutos).padStart(2, '0')}`,
    periodo,
  };
};
