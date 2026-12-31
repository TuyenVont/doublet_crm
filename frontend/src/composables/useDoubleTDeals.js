import {
  ref,
  computed,
  toValue,
  watch,
} from 'vue'

import {
  call,
  createListResource,
} from 'frappe-ui'

import {
  formatDate,
  timeAgo,
  formatCurrency,
} from '@/utils'
import { buildDealListFilters } from '@/utils/dealFilters'

const tr = (msg) => (typeof globalThis.__ === 'function' ? globalThis.__(msg) : msg)

export function useDoubleTDeals(options = {}) {
  const pipelines = ref([])
  const defaultPipeline = ref('')
  const pipelinesLoaded = ref(false)
  const stages = ref([])
  const stagesLoaded = ref(false)
  const contactLabels = ref({})
  const companyLabels = ref({})
  const campaignLabels = ref({})

  const pipelinesMap = computed(() => {
    const map = {}
    pipelines.value.forEach((p) => {
      map[p.name] = p
    })
    return map
  })

  const stagesMap = computed(() => {
    const map = {}
    stages.value.forEach((s) => {
      map[s.name] = s
    })
    return map
  })

  const filters = computed(() => {
    const selected = toValue(options)
    const resolvedPipeline =
      selected.pipeline || (selected.useDefaultPipelineWhenEmpty ? defaultPipeline.value : '')
    const filters = buildDealListFilters({ ...selected, pipeline: resolvedPipeline })
    if (selected.lifecycle) {
      const stageNames = stages.value
        .filter((stage) => stage.stage_type === selected.lifecycle)
        .map((stage) => stage.name)
      if (!selected.stage || !stageNames.includes(selected.stage)) {
        filters.stage = ['in', selected.stage ? [] : stageNames]
      }
    }
    return filters
  })

  async function fetchStages() {
    try {
      try {
        const pRes = await call('doublet_crm.api.pipelines.list_pipelines', {
          include_disabled: 0,
        })
        if (pRes && Array.isArray(pRes.pipelines)) {
          pipelines.value = pRes.pipelines
          defaultPipeline.value = pRes.default_pipeline || ''
        }
      } catch (e) {
        console.warn('Failed to fetch pipelines', e)
      } finally {
        pipelinesLoaded.value = true
      }

      const res = await call('frappe.client.get_list', {
        doctype: 'DoubleT Deal Stage',
        fields: [
          'name',
          'stage_name',
          'pipeline',
          'stage_type',
          'color',
          'sort_order',
          'enabled',
        ],
        filters: {
          enabled: 1,
        },
        order_by: 'sort_order asc',
        limit_page_length: 200,
      })
      stages.value = res || []

    } catch (error) {
      console.warn('Failed to fetch stages', error)
    } finally {
      stagesLoaded.value = true
    }
  }

  function getStageColor(stageName) {
    const s = stagesMap.value[stageName]
    if (!s) return 'text-ink-gray-5'
    if (s.stage_type === 'WON') return 'text-green-600'
    if (s.stage_type === 'LOST') return 'text-red-600'
    return 'text-blue-500'
  }

  const dealsResource = createListResource({
    doctype: 'DoubleT Deal',
    fields: [
      'name',
      'deal_title',
      'currency',
      'amount',
      'base_amount',
      'deal_owner',
      'deal_type',
      'contact',
      'company',
      'source_lead',
      'campaign',
      'utm_source',
      'utm_medium',
      'utm_campaign',
      'utm_content',
      'utm_term',
      'expected_close_date',
      'pipeline',
      'stage',
      'won_on',
      'lost_on',
      'lost_reason',
      'is_recurring',
      'renewal_status',
      'next_renewal_date',
      'renewed_from_deal',
      'renewal_cycle_no',
      'modified',
      'creation',
      'owner',
    ],
    filters: filters.value,
    orderBy: 'modified desc',
    pageLength: 20,
    auto: false,
  })

  let reloadRequest

  function reload() {
    if (stagesLoaded.value && !dealsResource.list.loading) reloadRequest = dealsResource.reload()
    return reloadRequest
  }

  watch([filters, stagesLoaded], async ([selected, ready], _, onCleanup) => {
    if (!ready) return
    let stale = false
    onCleanup(() => { stale = true })
    await reloadRequest?.catch(() => {})
    if (dealsResource.list.loading) {
      await dealsResource.list.promise.catch(() => {})
    }
    if (stale) return
    dealsResource.update({ filters: selected, start: 0 })
    return dealsResource.list.fetch()
  })

  fetchStages()

  function watchRelatedLabels(field, doctype, labelFields, labels, getLabel) {
    watch(
      () => {
        const names = (dealsResource.data || []).map((deal) => deal[field]).filter(Boolean)
        return JSON.stringify([...new Set(names)].sort())
      },
      async (key, _, onCleanup) => {
        let stale = false
        onCleanup(() => { stale = true })

        const names = JSON.parse(key)
        if (!names.length) {
          labels.value = {}
          return
        }

        try {
          const records = await call('frappe.client.get_list', {
            doctype,
            fields: ['name', ...labelFields],
            filters: { name: ['in', names] },
            limit_page_length: Math.max(names.length, 20),
          })
          if (!stale) {
            labels.value = Object.fromEntries(
              (records || []).map((record) => [record.name, getLabel(record) || record.name]),
            )
          }
        } catch (error) {
          if (!stale) console.warn(`Failed to load Deal labels for ${doctype}`, error)
        }
      },
      { immediate: true },
    )
  }

  watchRelatedLabels(
    'contact', 'DoubleT Contact', ['first_name', 'last_name'], contactLabels,
    (contact) => [contact.first_name, contact.last_name].filter(Boolean).join(' '),
  )
  watchRelatedLabels(
    'company', 'DoubleT Company', ['company_name'], companyLabels,
    (company) => company.company_name,
  )
  watchRelatedLabels(
    'campaign', 'DoubleT Campaign', ['campaign_name'], campaignLabels,
    (campaign) => campaign.campaign_name,
  )

  const dealsWithLabels = computed(() =>
    (dealsResource.data || []).map((deal) => ({
      ...deal,
      contact_label: contactLabels.value[deal.contact] || deal.contact || '',
      company_label: companyLabels.value[deal.company] || deal.company || '',
      campaign_label: campaignLabels.value[deal.campaign] || deal.campaign || '',
    })),
  )

  const columns = computed(() => [
    { label: tr('Deal Title'), key: 'deal_title', width: '260px' },
    { label: tr('Stage'), key: 'stage', width: '135px' },
    { label: tr('Amount'), key: 'amount', width: '145px', align: 'right' },
    { label: tr('Campaign'), key: 'campaign', width: '160px' },
    { label: tr('Contact'), key: 'contact', width: '160px' },
    { label: tr('Company'), key: 'company', width: '170px' },
    { label: tr('Owner'), key: 'deal_owner', width: '150px' },
    { label: tr('Close Date'), key: 'expected_close_date', width: '130px' },
    { label: tr('Last Modified'), key: 'modified', width: '130px' },
  ])

  const rows = computed(() => {
    return dealsWithLabels.value.map((deal) => ({
      name: deal.name,
      deal_title: deal.deal_title || deal.name,
      stage: {
        label: tr(
          stagesMap.value[deal.stage]?.stage_name ||
          deal.stage ||
          'No Stage'
        ),
        color: getStageColor(deal.stage),
      },
      amount: formatCurrency(deal.amount, deal.currency),
      campaign: deal.campaign_label || '-',
      contact:
        deal.contact_label || deal.contact || '-',
      company:
        deal.company_label || deal.company || '-',
      owner: deal.owner || '',
      deal_owner: {
        label: deal.deal_owner || deal.owner || tr('Unassigned'),
        full_name: deal.deal_owner || deal.owner || tr('Unassigned'),
      },
      expected_close_date: deal.expected_close_date || '-',
      modified: {
        label: formatDate(deal.modified),
        timeAgo: timeAgo(deal.modified),
      },
    }))
  })

  const totalCount = computed(() => {
    return dealsResource.data?.length || 0
  })

  return {
    pipelines,
    defaultPipeline,
    pipelinesMap,
    pipelinesLoaded,
    stages,
    dealsResource,
    dealsWithLabels,
    columns,
    rows,
    totalCount,
    reload,
    loadMore() {
      if (!dealsResource.list.loading && dealsResource.hasNextPage && dealsResource.data?.length) {
        dealsResource.update({ start: dealsResource.data.length - dealsResource.pageLength })
        dealsResource.next()
      }
    },
  }
}
