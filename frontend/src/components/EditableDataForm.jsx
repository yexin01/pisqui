import { useState } from 'react'
import { Edit3, Trash2, Plus, ChevronDown, ChevronRight } from 'lucide-react'

/**
 * Renders extracted JSON data as an editable form.
 * Supports strings, numbers, arrays of strings, and nested objects (1 level).
 */
function EditableDataForm({ data, onChange }) {
  const [collapsed, setCollapsed] = useState({})

  if (!data || typeof data !== 'object') return null

  const toggleCollapse = (key) => {
    setCollapsed(prev => ({ ...prev, [key]: !prev[key] }))
  }

  const handleFieldChange = (key, value) => {
    onChange({ ...data, [key]: value })
  }

  const handleArrayItemChange = (key, index, value) => {
    const arr = [...(data[key] || [])]
    arr[index] = value
    onChange({ ...data, [key]: arr })
  }

  const handleArrayItemRemove = (key, index) => {
    const arr = [...(data[key] || [])]
    arr.splice(index, 1)
    onChange({ ...data, [key]: arr })
  }

  const handleArrayItemAdd = (key) => {
    const arr = [...(data[key] || []), '']
    onChange({ ...data, [key]: arr })
  }

  const handleNestedChange = (parentKey, childKey, value) => {
    const nested = { ...(data[parentKey] || {}), [childKey]: value }
    onChange({ ...data, [parentKey]: nested })
  }

  const formatLabel = (key) =>
    key
      .replace(/^_/, '')
      .replace(/_/g, ' ')
      .replace(/\b\w/g, c => c.toUpperCase())

  const renderField = (key, value) => {
    // Skip internal/preview fields
    if (key.startsWith('_')) return null

    const label = formatLabel(key)

    // --- Array of strings ---
    if (Array.isArray(value) && value.every(v => typeof v === 'string' || typeof v === 'number')) {
      const isOpen = !collapsed[key]
      return (
        <div key={key} className="editable-field editable-array">
          <label className="editable-label" onClick={() => toggleCollapse(key)} style={{ cursor: 'pointer' }}>
            {isOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            {label}
            <span className="editable-count">{value.length} items</span>
          </label>
          {isOpen && (
            <div className="editable-array-items">
              {value.map((item, i) => (
                <div key={i} className="editable-array-row">
                  <input
                    type="text"
                    value={item}
                    onChange={e => handleArrayItemChange(key, i, e.target.value)}
                    className="editable-input"
                  />
                  <button
                    className="editable-remove-btn"
                    onClick={() => handleArrayItemRemove(key, i)}
                    title="Remove"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
              <button className="editable-add-btn" onClick={() => handleArrayItemAdd(key)}>
                <Plus size={14} /> Add Item
              </button>
            </div>
          )}
        </div>
      )
    }

    // --- Nested object (1 level) ---
    if (value && typeof value === 'object' && !Array.isArray(value)) {
      const isOpen = !collapsed[key]
      return (
        <div key={key} className="editable-field editable-nested">
          <label className="editable-label" onClick={() => toggleCollapse(key)} style={{ cursor: 'pointer' }}>
            {isOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
            {label}
          </label>
          {isOpen && (
            <div className="editable-nested-fields">
              {Object.entries(value).map(([childKey, childVal]) => (
                <div key={childKey} className="editable-field">
                  <label className="editable-label-sm">{formatLabel(childKey)}</label>
                  {typeof childVal === 'string' && childVal.length > 80 ? (
                    <textarea
                      value={childVal}
                      onChange={e => handleNestedChange(key, childKey, e.target.value)}
                      className="editable-textarea"
                      rows={3}
                    />
                  ) : (
                    <input
                      type={typeof childVal === 'number' ? 'number' : 'text'}
                      value={childVal ?? ''}
                      onChange={e => handleNestedChange(key, childKey, e.target.value)}
                      className="editable-input"
                    />
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )
    }

    // --- String (long → textarea, short → input) ---
    if (typeof value === 'string') {
      return (
        <div key={key} className="editable-field">
          <label className="editable-label">{label}</label>
          {value.length > 80 ? (
            <textarea
              value={value}
              onChange={e => handleFieldChange(key, e.target.value)}
              className="editable-textarea"
              rows={3}
            />
          ) : (
            <input
              type="text"
              value={value}
              onChange={e => handleFieldChange(key, e.target.value)}
              className="editable-input"
            />
          )}
        </div>
      )
    }

    // --- Number ---
    if (typeof value === 'number') {
      return (
        <div key={key} className="editable-field">
          <label className="editable-label">{label}</label>
          <input
            type="number"
            value={value}
            onChange={e => handleFieldChange(key, parseFloat(e.target.value) || 0)}
            className="editable-input"
          />
        </div>
      )
    }

    // --- Boolean ---
    if (typeof value === 'boolean') {
      return (
        <div key={key} className="editable-field editable-bool">
          <label className="editable-label">
            <input
              type="checkbox"
              checked={value}
              onChange={e => handleFieldChange(key, e.target.checked)}
            />
            {label}
          </label>
        </div>
      )
    }

    // Fallback: render as disabled text
    return (
      <div key={key} className="editable-field">
        <label className="editable-label">{label}</label>
        <input type="text" value={String(value ?? '')} disabled className="editable-input disabled" />
      </div>
    )
  }

  return (
    <div className="editable-data-form">
      <div className="editable-header">
        <Edit3 size={16} />
        <span>Review &amp; Edit Extracted Data</span>
      </div>
      <div className="editable-fields">
        {Object.entries(data).map(([key, value]) => renderField(key, value))}
      </div>
    </div>
  )
}

export default EditableDataForm
