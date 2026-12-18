import { computed, ref, toValue, watch } from 'vue'
import { call, createListResource } from 'frappe-ui'
import { formatDate, timeAgo } from '@/utils'

const tr = (msg) => (typeof globalThis.__ === 'function' ? globalThis.__(msg) : msg)

export function useDoubleTLeads(options = {}) {
  const campaignLabels = ref({})

  const filters = computed(() => {
    const selected = toValue(options) || {}
    const out = {}
    if (selected.campaign) out.campaign = selected.campaign
    if (selected.utmSource) out.utm_source = ['like', `%${String(selected.utmSource).trim()}%`]
    if (selected.utmCampaign) out.utm_campaign = ['like', `%${String(selected.utmCampaign).trim()}%`]
    return out
  })

  const leadsResource = createListResource({
    doctype: 'DoubleT Lead',
    fields: [
      'name',
      'first_name',
      'last_name',
      'phone',
      'email',
      'company_name',
      'source',
      'campaign',
      'utm_source',
      'utm_medium',
      'utm_campaign',
      'utm_content',
      'utm_term',
      'status',
      'lead_owner',
      'converted_on',
      'converted_contact',
      'converted_company',
      'converted_deal',
      'modified',
      'creation',
      'owner',
    ],
    filters: filters.value,
    orderBy: 'modified desc',
    pageLength: 20,
    auto: true,
  })

  watch(filters, async (selected, _, onCleanup) => {
    let stale = false
    onCleanup(() => { stale = true })
    if (leadsResource.list.loading) {
      await leadsResource.list.promise.catch(() => {})
    }
    if (stale) return
    leadsResource.update({ filters: selected, start: 0 })
    return leadsResource.list.fetch()
  })

  watch(
    () => {
      const names = (leadsResource.data || []).map((lead) => lead.campaign).filter(Boolean)
      return JSON.stringify([...new Set(names)].sort())
    },
    async (key, _, onCleanup) => {
      let stale = false
      onCleanup(() => { stale = true })
      const names = JSON.parse(key)
      if (!names.length) {
        campaignLabels.value = {}
        return
      }
      try {
        const records = await call('frappe.client.get_list', {
          doctype: 'DoubleT Campaign',
          fields: ['name', 'campaign_name'],
          filters: { name: ['in', names] },
          limit_page_length: Math.max(names.length, 20),
        })
        if (!stale) {
          campaignLabels.value = Object.fromEntries(
            (records || []).map((r) => [r.name, r.campaign_name || r.name])
          )
        }
      } catch {
        // ignore label fallback
      }
    },
    { immediate: true }
  )

  function getStatusColor(status) {
    switch (status) {
      case 'NEW':
        return 'text-blue-500'
      case 'CONTACTED':
        return 'text-cyan-600'
      case 'NURTURE':
        return 'text-orange-500'
      case 'QUALIFIED':
        return 'text-green-600'
      case 'CONVERTED':
        return 'text-green-700'
      case 'UNQUALIFIED':
        return 'text-gray-500'
      case 'JUNK':
        return 'text-red-500'
      default:
        return 'text-ink-gray-5'
    }
  }

  const columns = computed(() => [
    { label: tr('Full Name'), key: 'full_name', width: '200px' },
    { label: tr('Email'), key: 'email', width: '220px' },
    { label: tr('Company'), key: 'company_name', width: '180px' },
    { label: tr('Status'), key: 'status', width: '140px' },
    { label: tr('Source'), key: 'source', width: '140px' },
    { label: tr('Campaign'), key: 'campaign', width: '160px' },
    { label: tr('Phone'), key: 'phone', width: '150px' },
    { label: tr('Owner'), key: 'lead_owner', width: '160px' },
    { label: tr('Last Modified'), key: 'modified', width: '140px' },
  ])

  const rows = computed(() => {
    if (!leadsResource.data) return []

    return leadsResource.data.map((lead) => {
      const fullName =
        [lead.first_name, lead.last_name]
          .filter(Boolean)
          .join(' ') || lead.name

      return {
        name: lead.name,
        full_name: fullName,
        email: lead.email || '-',
        company_name: lead.company_name || '-',
        status: {
          label: tr(lead.status || 'NEW'),
          color: getStatusColor(lead.status),
        },
        source: lead.source || '-',
        campaign: campaignLabels.value[lead.campaign] || lead.campaign || '-',
        campaign_id: lead.campaign || '',
        utm_source: lead.utm_source || '',
        utm_medium: lead.utm_medium || '',
        utm_campaign: lead.utm_campaign || '',
        utm_content: lead.utm_content || '',
        utm_term: lead.utm_term || '',
        phone: lead.phone || '-',
        owner: lead.owner || '',
        lead_owner: {
          label: lead.lead_owner || lead.owner || tr('Unassigned'),
          full_name: lead.lead_owner || lead.owner || tr('Unassigned'),
        },
        modified: {
          label: formatDate(lead.modified),
          timeAgo: timeAgo(lead.modified),
        },
      }
    })
  })

  const totalCount = computed(() => {
    return leadsResource.data?.length || 0
  })

  return {
    leadsResource,
    columns,
    rows,
    totalCount,
    reload: () => leadsResource.reload(),
    loadMore: () => leadsResource.next(),
  }
}
