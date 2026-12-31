
import { createRouter, createWebHistory } from 'vue-router'

import DealsView from '@/pages/DealsView.vue'
const DealDetailView = () => import('@/pages/DealDetailView.vue')
const StagePlaybooksView = () => import('@/pages/StagePlaybooksView.vue')
const LeadAssignmentRulesView = () => import('@/pages/LeadAssignmentRulesView.vue')
const SalesTargetsView = () => import('@/pages/SalesTargetsView.vue')
const CustomFieldsSettingsView = () => import('@/pages/CustomFieldsSettingsView.vue')
const DealCreateView = () => import('@/pages/DealCreateView.vue')
import LeadsView from '@/pages/LeadsView.vue'
const FrappeLead = () => import('@/pages/FrappeLead.vue')
import ContactsView from '@/pages/ContactsView.vue'
const ContactDetailView = () => import('@/pages/ContactDetailView.vue')
import CompaniesView from '@/pages/CompaniesView.vue'
const ProductsView = () => import('@/pages/ProductsView.vue')
const ProductDetailView = () => import('@/pages/ProductDetailView.vue')
const ProductCategoriesView = () => import('@/pages/ProductCategoriesView.vue')
const PriceListsView = () => import('@/pages/PriceListsView.vue')
const QuotationsView = () => import('@/pages/QuotationsView.vue')
const QuotationForm = () => import('@/pages/QuotationForm.vue')
const QuotationTemplatesView = () => import('@/pages/QuotationTemplatesView.vue')
const OrdersView = () => import('@/pages/OrdersView.vue')
const OrderForm = () => import('@/pages/OrderForm.vue')
const AppointmentsView = () => import('@/pages/AppointmentsView.vue')
const CompanyDetailView = () => import('@/pages/CompanyDetailView.vue')
import PlaceholderView from '@/pages/PlaceholderView.vue'
const Dashboard = () => import('@/pages/Dashboard.vue')
const ReportsLayout = () => import('@/pages/ReportsLayout.vue')
const ReportsPage = () => import('@/pages/ReportsPage.vue')
const ContactCenterInbox = () => import('@/pages/ContactCenterInbox.vue')
const MessageTemplatesView = () => import('@/pages/MessageTemplatesView.vue')
import CallLogs from '@/pages/CallLogs.vue'
const ContactCenterCalls = () => import('@/pages/ContactCenterCalls.vue')
const CallLogDetails = () => import('@/components/Calls/CallLogDetails.vue')
const WooCommerceSettings = () => import('@/pages/WooCommerceSettings.vue')
const N8nSettings = () => import('@/pages/N8nSettings.vue')
const WebhooksSettings = () => import('@/pages/WebhooksSettings.vue')
const IntegrationsHub = () => import('@/pages/IntegrationsHub.vue')
const CampaignsView = () => import('@/pages/CampaignsView.vue')
const DataHygieneView = () => import('@/pages/DataHygieneView.vue')
const TeamsSettingsView = () => import('@/pages/TeamsSettingsView.vue')
import NotesView from './pages/Notes.vue'
import TasksView from './pages/Tasks.vue'
const routes = [
  {
    path: '/',
    redirect: '/deals',
  },
  {
    path: '/deals',
    name: 'Deals',
    component: DealsView,
  },
  {
    path: '/deals/new',
    name: 'DealCreate',
    component: DealCreateView,
  },
  {
    path: '/deals/:dealId',
    name: 'DealDetail',
    component: DealDetailView,
    props: true,
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: Dashboard,
    props: {
      title: 'Dashboard',
      description: 'DoubleT CRM Analytics & Overview',
    },
  },
  {
    path: '/sales-targets',
    name: 'SalesTargets',
    component: SalesTargetsView,
  },
  {
    path: '/reports',
    name: 'ReportsLayout',
    component: ReportsLayout,
    children: [
      { path: '', name: 'Reports', component: ReportsPage },
      {
        path: 'sales-performance',
        name: 'SalesPerformanceReport',
        component: ReportsPage,
        props: { reportKey: 'sales-performance' },
      },
      {
        path: 'period-comparison',
        name: 'PeriodComparisonReport',
        component: ReportsPage,
        props: { reportKey: 'period-comparison' },
      },
      {
        path: 'pipeline-analytics',
        name: 'PipelineAnalyticsReport',
        component: ReportsPage,
        props: { reportKey: 'pipeline-analytics' },
      },
      {
        path: 'quotation-order',
        name: 'QuotationOrderReport',
        component: ReportsPage,
        props: { reportKey: 'quotation-order' },
      },
      {
        path: 'customer-journey',
        name: 'CustomerJourneyReport',
        component: ReportsPage,
        props: { reportKey: 'customer-journey' },
      },
      {
        path: 'activity-contact-center',
        name: 'ActivityContactCenterReport',
        component: ReportsPage,
        props: { reportKey: 'activity-contact-center' },
      },
      {
        path: 'contact-center-frt-csat',
        name: 'ContactCenterFrtCsatReport',
        component: ReportsPage,
        props: { reportKey: 'contact-center-frt-csat' },
      },
      {
        path: 'smart-insights',
        name: 'SmartInsightsReport',
        component: ReportsPage,
        props: { reportKey: 'smart-insights' },
      },
      {
        path: 'marketing-roi',
        name: 'MarketingRoiReport',
        component: ReportsPage,
        props: { reportKey: 'marketing-roi' },
      },
    ],
  },
  {
    path: '/leads',
    name: 'Leads',
    component: LeadsView,
  },
  {
    path: '/campaigns',
    name: 'Campaigns',
    component: CampaignsView,
  },
  {
    path: '/data-hygiene',
    name: 'DataHygiene',
    component: DataHygieneView,
  },
  {
    path: '/leads/:leadId',
    name: 'LeadDetail',
    component: FrappeLead,
    props: true,
  },
  {
    path: '/contacts',
    name: 'Contacts',
    component: ContactsView,
  },
  {
    path: '/contacts/new',
    name: 'ContactCreate',
    component: ContactDetailView,
  },
  {
    path: '/contacts/:contactId',
    name: 'ContactDetail',
    component: ContactDetailView,
  },
  {
    path: '/companies',
    name: 'Companies',
    component: CompaniesView,
  },
  {
    path: '/companies/new',
    name: 'CompanyCreate',
    component: CompanyDetailView,
  },
  {
    path: '/companies/:companyId',
    name: 'CompanyDetail',
    component: CompanyDetailView,
  },
  {
    path: '/products/categories',
    name: 'ProductCategories',
    component: ProductCategoriesView,
  },
  {
    path: '/products',
    name: 'Products',
    component: ProductsView,
  },
  {
    path: '/products/:productId',
    name: 'ProductDetail',
    component: ProductDetailView,
    props: true,
  },
  {
    path: '/price-lists',
    name: 'PriceLists',
    component: PriceListsView,
  },
  { path: '/orders', name: 'Orders', component: OrdersView },
  { path: '/orders/new', name: 'OrderCreate', component: OrderForm },
  { path: '/orders/:orderId', name: 'OrderDetail', component: OrderForm },
  { path: '/appointments', name: 'Appointments', component: AppointmentsView },
  { path: '/appointments/new', name: 'AppointmentCreate', component: AppointmentsView },
  { path: '/appointments/:appointmentId', name: 'AppointmentDetail', component: AppointmentsView },
  { path: '/quotations', name: 'Quotations', component: QuotationsView },
  { path: '/quotation-templates', name: 'QuotationTemplates', component: QuotationTemplatesView },
  { path: '/quotations/new', name: 'QuotationCreate', component: QuotationForm },
  { path: '/quotations/:quotationId', name: 'QuotationDetail', component: QuotationForm, props: true },
  {
    path: '/notes',
    name: 'Notes',
    component: NotesView,
  },
{
  path: '/tasks',
  name: 'Tasks',
  component: TasksView,
},
  {
    path: '/contact-center/inbox',
    name: 'Inbox',
    component: ContactCenterInbox,
  },
  {
    path: '/contact-center/templates',
    name: 'MessageTemplates',
    component: MessageTemplatesView,
  },
  {
    path: '/contact-center/calls',
    name: 'Calls',
    component: ContactCenterCalls,
    children: [{ path: ':callId', name: 'CallDetail', component: CallLogDetails, props: true }],
  },
  {
    path: '/call-logs',
    name: 'Call Logs',
    component: CallLogs,
    children: [{ path: ':callId', name: 'CallHistoryDetail', component: CallLogDetails, props: true }],
    props: {
      title: 'Call Logs',
      description: 'DoubleT CRM Call Logs Management',
    },
  },
  {
    path: '/settings/integrations',
    name: 'Integrations',
    component: IntegrationsHub,
  },
  {
    path: '/settings/integrations/woocommerce',
    name: 'WooCommerceSettings',
    component: WooCommerceSettings,
  },
  {
    path: '/settings/integrations/n8n',
    name: 'N8nSettings',
    component: N8nSettings,
  },
  {
    path: '/settings/integrations/webhooks',
    name: 'WebhooksSettings',
    component: WebhooksSettings,
  },
  {
    path: '/settings/custom-fields',
    name: 'CustomFieldsSettings',
    component: CustomFieldsSettingsView,
  },
  {
    path: '/settings/teams',
    name: 'TeamsSettings',
    component: TeamsSettingsView,
  },
  {
    path: '/settings/stage-playbooks',
    name: 'StagePlaybooks',
    component: StagePlaybooksView,
  },
  {
    path: '/settings/lead-assignment-rules',
    name: 'LeadAssignmentRules',
    component: LeadAssignmentRulesView,
  },
]

const router = createRouter({
  history: createWebHistory('/doublet-crm'),
  routes,
})

export default router
