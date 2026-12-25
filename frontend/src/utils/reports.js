export const REPORTS_HOME_ROUTE = Object.freeze({ name: 'Reports' })

export const REPORT_SECTIONS = Object.freeze([
  {
    key: 'sales-performance',
    name: 'SalesPerformanceReport',
    title: 'Sales Performance',
    description: 'Review sales outcomes and team performance over time.',
    icon: 'trending-up',
  },
  {
    key: 'period-comparison',
    name: 'PeriodComparisonReport',
    title: 'Period Comparison (MoM / QoQ)',
    description: 'Compare revenue, leads, won deals, conversion rate, and AOV across periods.',
    icon: 'bar-chart-2',
  },
  {
    key: 'pipeline-analytics',
    name: 'PipelineAnalyticsReport',
    title: 'Pipeline Analytics',
    description: 'Understand deal movement, stages, and pipeline health.',
    icon: 'filter',
  },
  {
    key: 'quotation-order',
    name: 'QuotationOrderReport',
    title: 'Quotation & Order',
    description: 'Analyze the flow from quotations to confirmed orders.',
    icon: 'file-text',
  },
  {
    key: 'customer-journey',
    name: 'CustomerJourneyReport',
    title: 'Customer Journey',
    description: 'Explore customer progression across the CRM lifecycle.',
    icon: 'map',
  },
  {
    key: 'activity-contact-center',
    name: 'ActivityContactCenterReport',
    title: 'Activity & Contact Center',
    description: 'Review CRM activity and contact center engagement.',
    icon: 'phone-call',
  },
  {
    key: 'contact-center-frt-csat',
    name: 'ContactCenterFrtCsatReport',
    title: 'Contact Center FRT & CSAT',
    description: 'Track first response time, SLA compliance, and CSAT scores.',
    icon: 'message-square',
  },
  {
    key: 'smart-insights',
    name: 'SmartInsightsReport',
    title: 'Smart Insights',
    description: 'Act on current alerts and transparent Deal health factors.',
    icon: 'alert-triangle',
  },
  {
    key: 'marketing-roi',
    name: 'MarketingRoiReport',
    title: 'Marketing & ROI',
    description: 'Compare campaign revenue vs cost, ROI/ROAS, UTM sources, and customer journey.',
    icon: 'target',
  },
])

export function getReportSection(key) {
  return REPORT_SECTIONS.find((section) => section.key === key)
}
