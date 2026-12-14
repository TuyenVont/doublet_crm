function formatMetric(value) {
  return value === null || value === undefined ? '—' : String(value)
}

export function buildReturningBadge(status, translate = (s) => s) {
  if (!status || typeof status !== 'object' || !status.is_returning) {
    return {
      show: false,
      label: '',
      tooltip: '',
    }
  }

  const ordersText = formatMetric(status.order_count)
  const dealsText = formatMetric(status.won_deal_count)
  return {
    show: true,
    label: translate('Returning Customer'),
    tooltip: `${translate('Orders')}: ${ordersText} · ${translate('Won Deals')}: ${dealsText}`,
  }
}
