package de.hansnatur.abilityfinder

import android.os.Bundle
import android.text.Editable
import android.text.TextWatcher
import android.view.View
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.recyclerview.widget.LinearLayoutManager
import de.hansnatur.abilityfinder.databinding.ActivityMainBinding
import java.util.Locale

class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding
    private lateinit var adapter: AbilityAdapter
    private lateinit var all: List<Ability>
    private var german: Boolean = true

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        all = AbilityRepository.load(this)
        german = Locale.getDefault().language != "en"

        adapter = AbilityAdapter(all, german)
        binding.recyclerView.layoutManager = LinearLayoutManager(this)
        binding.recyclerView.adapter = adapter

        binding.langToggle.check(if (german) R.id.btnDe else R.id.btnEn)
        binding.langToggle.addOnButtonCheckedListener { _, checkedId, isChecked ->
            if (!isChecked) return@addOnButtonCheckedListener
            german = checkedId == R.id.btnDe
            applyFilter(binding.searchInput.text?.toString().orEmpty())
        }

        binding.searchInput.addTextChangedListener(object : TextWatcher {
            override fun beforeTextChanged(s: CharSequence?, st: Int, c: Int, a: Int) {}
            override fun onTextChanged(s: CharSequence?, st: Int, b: Int, c: Int) {}
            override fun afterTextChanged(s: Editable?) {
                applyFilter(s?.toString().orEmpty())
            }
        })

        applyFilter("")

        // Check for updated ability data in the background (offline-safe).
        AbilityRepository.refreshFromRemote(this) { fresh ->
            if (fresh != null) {
                all = fresh
                applyFilter(binding.searchInput.text?.toString().orEmpty())
                Toast.makeText(this, R.string.data_updated, Toast.LENGTH_SHORT).show()
            }
        }
    }

    private fun applyFilter(query: String) {
        val results = AbilityRepository.search(all, query)
        adapter.update(results, german)
        binding.emptyState.visibility = if (results.isEmpty()) View.VISIBLE else View.GONE
    }
}
