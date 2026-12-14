import React, { Component } from 'react';
import $ from 'jquery';
import '../stylesheets/FormView.css';

class FormView extends Component {
  constructor(props) {
    super();
    this.state = {
      question: '',
      answer: '',
      difficulty: 1,
      category: 1,
      categories: {},
    };
  }

  componentDidMount() {
    $.ajax({
      url: `/categories`,
      type: 'GET',
      success: (result) => {
        this.setState({
          categories: result.categories,
          category: Object.keys(result.categories)[0] || '',
        });
        return;
      },
      error: (error) => {
        alert('Unable to load categories. Please try your request again');
        return;
      },
    });
  }

  submitQuestion = (event) => {
    event.preventDefault();
    $.ajax({
      url: '/questions',
      type: 'POST',
      dataType: 'json',
      contentType: 'application/json',
      data: JSON.stringify({
        question: this.state.question,
        answer: this.state.answer,
        difficulty: this.state.difficulty,
        category: this.state.category,
      }),
      success: (result) => {
        this.setState({
          question: '', answer: '', difficulty: 1,
          category: Object.keys(this.state.categories)[0] || '',
        });
        return;
      },
      error: (error) => {
        alert('Unable to add question. Please try your request again');
        return;
      },
    });
  };

  handleChange = (event) => {
    this.setState({ [event.target.name]: event.target.value });
  };

  render() {
    return (
      <div id='add-form'>
        <h2>Add a New Trivia Question</h2>
        <form
          className='form-view'
          id='add-question-form'
          onSubmit={this.submitQuestion}
        >
          <label>
            Question
            <input type='text' name='question' required
              value={this.state.question} onChange={this.handleChange} />
          </label>
          <label>
            Answer
            <input type='text' name='answer' required
              value={this.state.answer} onChange={this.handleChange} />
          </label>
          <label>
            Difficulty
            <select name='difficulty' value={this.state.difficulty}
              onChange={this.handleChange}>
              <option value='1'>1</option>
              <option value='2'>2</option>
              <option value='3'>3</option>
              <option value='4'>4</option>
              <option value='5'>5</option>
            </select>
          </label>
          <label>
            Category
            <select name='category' value={this.state.category}
              onChange={this.handleChange}>
              {Object.keys(this.state.categories).map((id) => {
                return (
                  <option key={id} value={id}>
                    {this.state.categories[id]}
                  </option>
                );
              })}
            </select>
          </label>
          <input type='submit' className='button' value='Submit'
            disabled={!Object.keys(this.state.categories).length} />
        </form>
      </div>
    );
  }
}

export default FormView;
