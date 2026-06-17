package de.hansnatur.abilityfinder

import android.view.LayoutInflater
import android.view.ViewGroup
import androidx.recyclerview.widget.RecyclerView
import de.hansnatur.abilityfinder.databinding.ItemAbilityBinding

class AbilityAdapter(
    private var items: List<Ability>,
    private var german: Boolean
) : RecyclerView.Adapter<AbilityAdapter.VH>() {

    inner class VH(val binding: ItemAbilityBinding) : RecyclerView.ViewHolder(binding.root)

    fun update(newItems: List<Ability>, german: Boolean) {
        this.items = newItems
        this.german = german
        notifyDataSetChanged()
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): VH {
        val binding = ItemAbilityBinding.inflate(
            LayoutInflater.from(parent.context), parent, false
        )
        return VH(binding)
    }

    override fun getItemCount(): Int = items.size

    override fun onBindViewHolder(holder: VH, position: Int) {
        val a = items[position]
        val ctx = holder.binding.root.context

        holder.binding.abilityName.text = when {
            a.nameDe.isNotEmpty() && !a.nameDe.equals(a.nameEn, ignoreCase = true) ->
                "${a.nameEn}  /  ${a.nameDe}"
            else -> a.nameEn
        }

        holder.binding.abilityType.text = when (a.type) {
            "action" -> ctx.getString(R.string.type_action)
            "ability_word" -> ctx.getString(R.string.type_ability_word)
            else -> ctx.getString(R.string.type_ability)
        }

        val reminder = if (german) a.reminderDe.ifEmpty { a.reminderEn }
        else a.reminderEn.ifEmpty { a.reminderDe }

        holder.binding.abilityReminder.text =
            reminder.ifEmpty { ctx.getString(R.string.no_reminder) }
    }
}
